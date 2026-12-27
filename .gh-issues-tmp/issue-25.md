## Goal
Provide a small script that builds the demo SQLite database used by every example and screenshot.

## Spec
Section 17.1.

## Tasks
- [ ] `examples/seed.py`, standard library only (runs as `python examples/seed.py [--force]` from any working directory).
- [ ] DB path = `Path(__file__).resolve().with_name("shop.db")`. If it exists without `--force`: stderr `examples/shop.db already exists (use --force to rebuild)`, exit 1. With `--force`: delete it first.
- [ ] Schema exactly as in Section 17.1 (`customers`, `orders`).
- [ ] Rows exactly as in the Section 17.1 tables: 5 customers, 9 orders; `customer_id = 99` on order 7; `total` inserted as REAL (-10.00 on order 6, 0.00 on order 9); `coupon_code` NULL where shown; `T` = `datetime.now(timezone.utc).date()` and all dates are ISO text relative to `T` (order 8 is `T + 7 days`, the rest are past dates).
- [ ] One transaction, commit, close. Print `Created {absolute path} (5 customers, 9 orders)`, exit 0.

## Done when
- `python examples/seed.py --force` prints the line above and creates `examples/shop.db`.
- A second run without `--force` prints the stderr message and exits 1.
- A quick check in `sqlite3` shows 5 customers, 9 orders, one duplicate email, one `pendig` status, one negative total, one orphan customer_id, one future date, one coupon `ab-1`.

## Notes
`examples/shop.db` is generated and git-ignored. Do not commit it.