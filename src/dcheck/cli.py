"""Command line interface for dcheck."""

import textwrap

import click

from . import __version__

EPILOG = """Examples:
  dcheck run --db shop.db --rules dcheck.toml
  dcheck run --db shop.db --rules dcheck.toml --format json
  dcheck validate --rules dcheck.toml"""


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


def _placeholder(name: str) -> None:
    click.echo(f"The '{name}' command is not implemented yet.", err=True)
    raise SystemExit(1)


@main.command(help="Run all checks against a SQLite database and print a report.")
def run() -> None:
    _placeholder("run")


@main.command(help="Check a rules file for mistakes without opening a database.")
def validate() -> None:
    _placeholder("validate")


@main.command(help="List the built-in rule types.")
def rules() -> None:
    _placeholder("rules")


@main.command(help="Create a starter rules file.")
def init() -> None:
    _placeholder("init")
