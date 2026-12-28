"""End-to-end checks of the demo database fixture (spec Section 17.1)."""
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "examples" / "seed.py"


def test_seed_cli_builds_exact_fixture_and_guards_existing_database(tmp_path):
    examples = tmp_path / "examples"
    examples.mkdir()
    script = examples / "seed.py"
    shutil.copyfile(SOURCE, script)
    db = examples / "shop.db"

    def run(*args):
        return subprocess.run(
            [sys.executable, str(script), *args],
            cwd=tmp_path,
            capture_output=True,
            text=True,
            check=False,
        )

    before = datetime.now(timezone.utc).date()
    result = run()
    after = datetime.now(timezone.utc).date()
    assert (result.returncode, result.stdout, result.stderr) == (
        0, f"Created {db} (5 customers, 9 orders)\n", ""
    )
    with closing(sqlite3.connect(db)) as conn, conn:
        customers = conn.execute(
            "SELECT id, email, created_at FROM customers ORDER BY id"
        ).fetchall()
        orders = conn.execute(
            "SELECT id, customer_id, status, total, order_date, coupon_code, "
            "typeof(total) FROM orders ORDER BY id"
        ).fetchall()
        assert conn.execute(
            "SELECT name, type FROM pragma_table_info('customers')"
        ).fetchall() == [("id", "INTEGER"), ("email", "TEXT"), ("created_at", "TEXT")]
        assert conn.execute(
            "SELECT name, type FROM pragma_table_info('orders')"
        ).fetchall() == [
            ("id", "INTEGER"), ("customer_id", "INTEGER"), ("status", "TEXT"),
            ("total", "REAL"), ("order_date", "TEXT"), ("coupon_code", "TEXT")
        ]

    # Account for a possible midnight UTC boundary during the subprocess.
    def expected(day):
        def stamp(offset):
            return (day + timedelta(days=offset)).isoformat()

        return (
            [(1, "ana@example.com", stamp(-60)), (2, "ben@example.com", stamp(-59)),
             (3, "ana@example.com", stamp(-58)), (4, "cara@example.com", stamp(-57)),
             (5, "dan@example.com", stamp(-50))],
            [(1, 1, "paid", 42.50, stamp(-40), "SAVE10", "real"),
             (2, 2, "shipped", 18.00, stamp(-39), None, "real"),
             (3, 1, "pending", 5.00, stamp(-38), "WELCOME", "real"),
             (4, 3, "paid", 99.99, stamp(-37), "SAVE10", "real"),
             (5, 2, "pendig", 20.00, stamp(-36), None, "real"),
             (6, 4, "paid", -10.00, stamp(-35), "NEW20", "real"),
             (7, 99, "pending", 12.00, stamp(-34), None, "real"),
             (8, 5, "pending", 7.50, stamp(7), "ab-1", "real"),
             (9, 3, "shipped", 0.00, stamp(-33), None, "real")],
        )

    assert (customers, orders) in (expected(before), expected(after))

    original = db.read_bytes()
    refused = run()
    assert refused.returncode == 1
    assert refused.stdout == ""
    assert refused.stderr == "examples/shop.db already exists (use --force to rebuild)\n"
    assert db.read_bytes() == original

    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("DELETE FROM orders")
    rebuilt = run("--force")
    assert (rebuilt.returncode, rebuilt.stdout, rebuilt.stderr) == (
        0, f"Created {db} (5 customers, 9 orders)\n", ""
    )
    with closing(sqlite3.connect(db)) as conn, conn:
        assert conn.execute("SELECT COUNT(*) FROM customers").fetchone() == (5,)
        assert conn.execute("SELECT COUNT(*) FROM orders").fetchone() == (9,)
