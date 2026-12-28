"""Command line interface for dcheck."""

import os
import sys
import textwrap
from collections.abc import Mapping
from pathlib import Path

import click

from . import __version__
from .config import load_rules_file
from .database import Database
from .engine import run_checks
from .errors import ConfigError, DatabaseOpenError, RulesFileError
from .models import RulesConfig
from .report import render_json, render_text
from .rules import RULES

EPILOG = """Examples:
  dcheck run --db shop.db --rules dcheck.toml
  dcheck run --db shop.db --rules dcheck.toml --format json
  dcheck validate --rules dcheck.toml"""

INIT_TEMPLATE = """# dcheck rules file. schema_version must stay the first key.
# Rule reference: run `dcheck rules` or see README.md.
# Validate without a database: dcheck validate --rules <this file>
schema_version = 1

[settings]
timeout_seconds = 30
sample_limit = 3
max_value_length = 60

[[checks]]
name = "customers_id_not_null"
type = "not_null"
table = "customers"
column = "id"

[[checks]]
name = "customers_email_unique"
type = "unique"
table = "customers"
column = "email"

[[checks]]
name = "customers_created_not_future"
type = "in_range"
table = "customers"
column = "created_at"
max = "today"

[[checks]]
name = "orders_id_not_null"
type = "not_null"
table = "orders"
column = "id"

[[checks]]
name = "orders_status_accepted"
type = "accepted_values"
table = "orders"
column = "status"
values = ["pending", "paid", "shipped", "cancelled"]

[[checks]]
name = "orders_total_in_range"
type = "in_range"
table = "orders"
column = "total"
min = 0

[[checks]]
name = "orders_customer_fk"
type = "foreign_key"
table = "orders"
column = "customer_id"
ref_table = "customers"
ref_column = "id"

[[checks]]
name = "orders_order_date_not_future"
type = "in_range"
table = "orders"
column = "order_date"
max = "today"

[[checks]]
name = "orders_row_count"
type = "row_count"
table = "orders"
min = 1

[[checks]]
name = "orders_coupon_format"
type = "regex_match"
table = "orders"
column = "coupon_code"
pattern = "^[A-Z0-9]{4,10}$"
severity = "warning"

[[checks]]
name = "orders_shipped_positive"
type = "custom_sql"
description = "A shipped order must have a positive total."
sql = "SELECT id, status, total FROM orders WHERE status = 'shipped' AND total <= 0"
"""


class DcheckGroup(click.Group):
    """Click group that keeps the epilog line breaks and indentation as written."""

    def format_epilog(self, ctx: click.Context, formatter: click.HelpFormatter) -> None:
        if self.epilog:
            formatter.write_paragraph()
            formatter.write(textwrap.indent(self.epilog, "  ") + "\n")


@click.group(
    cls=DcheckGroup,
    invoke_without_command=True,
    epilog=EPILOG,
)
@click.version_option(
    version=__version__,
    prog_name="dcheck",
    message="%(prog)s %(version)s",
)
@click.pass_context
def main(ctx: click.Context) -> None:
    """Read-only data quality checks for SQLite databases."""
    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())
        ctx.exit(0)


def use_color(no_color: bool, env: Mapping[str, str], isatty: bool) -> bool:
    """Decide whether text output sent to stdout can use ANSI colors."""
    return (not no_color) and ("NO_COLOR" not in env) and isatty


def _load_rules_or_exit(rules_path: str) -> RulesConfig:
    try:
        return load_rules_file(rules_path)
    except RulesFileError as exc:
        click.echo(f"ERROR: {exc}", err=True)
        raise SystemExit(2)
    except ConfigError as exc:
        click.echo(f"ERROR: invalid rules file: {rules_path}", err=True)
        for message in exc.messages:
            click.echo(f"  - {message}", err=True)
        raise SystemExit(2)


def _run(
    db_path: str,
    rules_path: str,
    format_: str,
    samples: int | None,
    timeout: int | None,
    output_path: str | None,
    no_color: bool,
    quiet: bool,
) -> None:
    config = _load_rules_or_exit(rules_path)

    try:
        db = Database(db_path)
    except DatabaseOpenError as exc:
        click.echo(f"ERROR: {exc}", err=True)
        raise SystemExit(2)

    try:
        report = run_checks(
            config,
            db,
            database=db_path,
            rules_file=rules_path,
            samples=samples,
            timeout=timeout,
        )
    finally:
        db.close()

    if format_ == "json":
        rendered = render_json(report)
        color = False
    else:
        color = (
            use_color(no_color, os.environ, sys.stdout.isatty())
            if output_path is None
            else False
        )
        rendered = render_text(report, color=color, quiet=quiet)

    if output_path is None:
        click.echo(rendered, nl=False, color=color)
    else:
        try:
            with open(output_path, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(rendered)
        except OSError as exc:
            reason = exc.strerror or str(exc)
            click.echo(
                f"ERROR: cannot write report to {output_path}: {reason}",
                err=True,
            )
            raise SystemExit(2)
        click.echo(f"Report written to {output_path}")

    raise SystemExit(report.exit_code)


@main.command(help="Run all checks against a SQLite database and print a report.")
@click.option(
    "--db",
    "db_path",
    required=True,
    metavar="PATH",
    help="Path to the SQLite database file. It is opened read-only.",
)
@click.option(
    "--rules",
    "rules_path",
    required=True,
    metavar="PATH",
    help="Path to the rules file (TOML).",
)
@click.option(
    "--format",
    "format_",
    type=click.Choice(["text", "json"]),
    default="text",
    metavar="FMT",
    help="Output format.",
)
@click.option(
    "--samples",
    type=click.IntRange(0, 20),
    default=None,
    metavar="N",
    help="Failing rows to show per check. Overrides settings.sample_limit.",
)
@click.option(
    "--timeout",
    type=click.IntRange(1, 600),
    default=None,
    metavar="S",
    help="Per-check timeout in seconds. Overrides settings.timeout_seconds.",
)
@click.option(
    "--output",
    "output_path",
    default=None,
    metavar="PATH",
    help="Write the report to this file instead of stdout.",
)
@click.option(
    "--no-color",
    is_flag=True,
    default=False,
    help="Do not use colors.",
)
@click.option(
    "--quiet",
    is_flag=True,
    default=False,
    help="Show only checks that did not pass, plus the summary (text format only).",
)
def run(
    db_path: str,
    rules_path: str,
    format_: str,
    samples: int | None,
    timeout: int | None,
    output_path: str | None,
    no_color: bool,
    quiet: bool,
) -> None:
    try:
        _run(
            db_path,
            rules_path,
            format_,
            samples,
            timeout,
            output_path,
            no_color,
            quiet,
        )
    except KeyboardInterrupt:
        click.echo("Interrupted.", err=True)
        raise SystemExit(130)


@main.command(help="Check a rules file for mistakes without opening a database.")
@click.option(
    "--rules",
    "rules_path",
    required=True,
    metavar="PATH",
    help="Path to the rules file (TOML).",
)
def validate(rules_path: str) -> None:
    try:
        config = _load_rules_or_exit(rules_path)
    except KeyboardInterrupt:
        click.echo("Interrupted.", err=True)
        raise SystemExit(130)
    count = len(config.checks)
    word = "check" if count == 1 else "checks"
    click.echo(f"OK: {count} {word}")


@main.command(help="List the built-in rule types.")
def rules() -> None:
    names = sorted(RULES)
    lines = [f"Built-in rule types ({len(names)}):", ""]
    lines.extend(f"  {name:<16}  {RULES[name].summary}" for name in names)
    click.echo("\n".join(lines))


@main.command(help="Create a starter rules file.")
@click.option(
    "--path",
    "path",
    default="dcheck.toml",
    metavar="PATH",
    help="Path of the rules file to create (default dcheck.toml).",
)
@click.option(
    "--force",
    is_flag=True,
    default=False,
    help="Overwrite the rules file if it already exists.",
)
def init(path: str, force: bool) -> None:
    target = Path(path)
    if target.exists() and not force:
        click.echo(
            f"ERROR: {path} already exists (use --force to overwrite)",
            err=True,
        )
        raise SystemExit(2)
    try:
        with target.open("w", encoding="utf-8", newline="\n") as handle:
            handle.write(INIT_TEMPLATE)
    except OSError as exc:
        reason = exc.strerror or str(exc)
        click.echo(f"ERROR: cannot write {path}: {reason}", err=True)
        raise SystemExit(2)
    click.echo(f"Created {path}")
