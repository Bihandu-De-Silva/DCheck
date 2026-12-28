"""Create the intentionally imperfect example database from spec Section 17.1."""

import argparse
import sqlite3
import sys
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Rebuild the example database")
    args = parser.parse_args()

    db_path = Path(__file__).resolve().with_name("shop.db")
    if db_path.exists():
        if not args.force:
            print(
                "examples/shop.db already exists (use --force to rebuild)",
                file=sys.stderr,
            )
            return 1
        db_path.unlink()

    today = datetime.now(timezone.utc).date()

    def date(offset: int) -> str:
        return (today + timedelta(days=offset)).isoformat()

    customers = [
        (1, "ana@example.com", date(-60)),
        (2, "ben@example.com", date(-59)),
        (3, "ana@example.com", date(-58)),
        (4, "cara@example.com", date(-57)),
        (5, "dan@example.com", date(-50)),
    ]
    orders = [
        (1, 1, "paid", 42.50, date(-40), "SAVE10"),
        (2, 2, "shipped", 18.00, date(-39), None),
        (3, 1, "pending", 5.00, date(-38), "WELCOME"),
        (4, 3, "paid", 99.99, date(-37), "SAVE10"),
        (5, 2, "pendig", 20.00, date(-36), None),
        (6, 4, "paid", -10.00, date(-35), "NEW20"),
        (7, 99, "pending", 12.00, date(-34), None),
        (8, 5, "pending", 7.50, date(7), "ab-1"),
        (9, 3, "shipped", 0.00, date(-33), None),
    ]

    with closing(sqlite3.connect(db_path)) as conn, conn:
        conn.execute("BEGIN")
        conn.execute("""
            CREATE TABLE customers (
                id INTEGER PRIMARY KEY,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE orders (
                id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                status TEXT NOT NULL,
                total REAL NOT NULL,
                order_date TEXT NOT NULL,
                coupon_code TEXT
            )
        """)
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?)", customers)
        conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?)", orders)

    print(f"Created {db_path} (5 customers, 9 orders)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
