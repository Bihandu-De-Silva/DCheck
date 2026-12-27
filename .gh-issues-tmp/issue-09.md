## Goal
Give rules safe query helpers and make every SQLite call obey a hard deadline.

## Spec
Sections 8.5, 14 (SEC-6, SEC-7), 18.4.

## Tasks
- [ ] Add to `Database`:
  - `time_limit(seconds: float)`: context manager. On enter, set `deadline = time.monotonic() + seconds` and install `conn.set_progress_handler(handler, 1000)` where `handler()` returns `1` when `time.monotonic() >= deadline`, else `0`. On exit, clear the handler and the deadline (also on exceptions).
  - `time_exceeded() -> bool`: True only while a deadline is active and passed; False when no deadline is active.
  - `scalar(sql, params=()) -> Any`: first column of the first row, or `None` when there is no row.
  - `rows(sql, params=()) -> list[dict[str, Any]]`: dicts keyed by `cursor.description` names, deduplicated with `dedupe_names(names)` (keep the first name; later duplicates get `_2`, `_3`, ... until unique; input `a, a, a_2` becomes `a, a_2, a_2_2`). No key is dropped.
  - `stream(sql, params=()) -> Iterator`: returns the cursor for row-by-row iteration (used by `regex_match`).
  - Timeout mapping in `scalar`, `rows`, `stream` and cursor iteration: a `sqlite3.OperationalError` with message `interrupted` while `time_exceeded()` is True raises `QueryTimeout`; any other `sqlite3.Error` is re-raised unchanged.
  - Internals accept float limits (tests pass tiny values such as `0.000001`).
- [ ] Tests in `tests/test_security.py`:
  - `test_dedupe_names`: `[a, a]` -> `[a, a_2]`; `[a, a, a_2]` -> `[a, a_2, a_2_2]`; no duplicates unchanged.
  - `rows` returns dicts with the right keys and values; `scalar` returns `None` for an empty result; `stream` yields tuples.
  - `test_sec_6_timeout_database`: `with db.time_limit(1): db.scalar("WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c) SELECT count(*) FROM c")` raises `QueryTimeout` and finishes in under 3 seconds.
  - `time_exceeded()` is False outside `time_limit` and after the block exits.
  - A tiny float limit (`0.000001`) on a recursive query raises `QueryTimeout`.

## Done when
- The tests above pass.
- After a timeout, later queries on the same connection still work (the handler is cleared).