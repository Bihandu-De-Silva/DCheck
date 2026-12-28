"""Build examples/shop.db with the example data (spec Section 17.1)."""

import argparse
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

DB_PATH = Path(__file__).resolve().with_name("shop.db")

SCHEMA = (
    """
    CREATE TABLE customers (
      id INTEGER PRIMARY KEY,
      email TEXT NOT NULL,
      created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE orders (
      id INTEGER PRIMARY KEY,
      customer_id INTEGER NOT NULL,
      status TEXT NOT NULL,
      total REAL NOT NULL,
      order_date TEXT NOT NULL,
      coupon_code TEXT
    )
    """,
)


def day(today, offset):
    """Return an ISO date string offset days from today."""
    return (today + timedelta(days=offset)).isoformat()


def build_rows(today):
    customers = [
        (1, "ana@example.com", day(today, -60)),
        (2, "ben@example.com", day(today, -59)),
        (3, "ana@example.com", day(today, -58)),
        (4, "cara@example.com", day(today, -57)),
        (5, "dan@example.com", day(today, -50)),
    ]
    orders = [
        (1, 1, "paid", 42.50, day(today, -40), "SAVE10"),
        (2, 2, "shipped", 18.00, day(today, -39), None),
        (3, 1, "pending", 5.00, day(today, -38), "WELCOME"),
        (4, 3, "paid", 99.99, day(today, -37), "SAVE10"),
        (5, 2, "pendig", 20.00, day(today, -36), None),
        (6, 4, "paid", -10.00, day(today, -35), "NEW20"),
        (7, 99, "pending", 12.00, day(today, -34), None),
        (8, 5, "pending", 7.50, day(today, 7), "ab-1"),
        (9, 3, "shipped", 0.00, day(today, -33), None),
    ]
    return customers, orders


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create the example shop.db database."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Rebuild the database if it already exists.",
    )
    args = parser.parse_args(argv)

    if DB_PATH.exists():
        if not args.force:
            print(
                "examples/shop.db already exists (use --force to rebuild)",
                file=sys.stderr,
            )
            return 1
        DB_PATH.unlink()

    today = datetime.now(timezone.utc).date()
    customers, orders = build_rows(today)

    conn = sqlite3.connect(str(DB_PATH))
    try:
        conn.execute("BEGIN")
        for statement in SCHEMA:
            conn.execute(statement)
        conn.executemany(
            "INSERT INTO customers (id, email, created_at) VALUES (?, ?, ?)",
            customers,
        )
        conn.executemany(
            "INSERT INTO orders (id, customer_id, status, total, order_date, "
            "coupon_code) VALUES (?, ?, ?, ?, ?, ?)",
            orders,
        )
        conn.commit()
    finally:
        conn.close()

    print(f"Created {DB_PATH} (5 customers, 9 orders)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
