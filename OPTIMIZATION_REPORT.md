# Optimization Report - dcheck

I am a 5th semester software design student. This is my short report about the
last pass I made over the `dcheck` code base. I did not try to rewrite the tool.
I tried to find small, safe changes that make it do less repeated work, while
keeping every rule, message, exit code, and security property the same.

## Why I did this pass

The project already met its spec and all 246 tests passed. Before I called it
finished, I read all source files again and asked a simple question: where does
the code repeat work that it does not need to repeat? I did not want to add
new features or dependencies. The tool is small and its runtime dependency is
only `click`, and I wanted to keep it that way.

I used the project spec and issue list as my limits. The spec requires read-only
database access, hard timeouts, ASCII-only reports, and no new source files.
That meant some optimizations were not allowed. For example, I could not cache
database data in places the spec did not allow, and I could not change SQL
queries in ways that could change rule results.

## Changes I made

### 1. Faster text cleaning and ASCII escaping (`report.py`)

Every message, sample key, sample value, and header path goes through
`clean_text()` and `ascii_safe()`. The old code looped over every character in
Python and built a new list, even when the string had no control characters and
was already plain ASCII. Most reports are plain ASCII, so this work was done
for nothing in the common case.

I added two precompiled regular expressions at module level. `clean_text()` now
does a quick check for control characters first. If there are none, it returns
the original string. `ascii_safe()` calls `clean_text()` and returns early when
the result is already ASCII. The original character-by-character code stays as
the fallback, so escaping rules for control characters, non-ASCII characters,
and code points above `0xFFFF` are unchanged.

I measured this with `timeit` on this machine, 20,000 calls per run, using an
80-character ASCII string:

| Function | Before (us per call) | After (us per call) |
|---|---:|---:|
| `clean_text` | 5.291 | 0.345 |
| `ascii_safe` | 9.317 | 0.393 |

This is a micro-benchmark, not a full program benchmark, but it shows that the
common path avoids almost all the Python-level work.

I also compiled the whitespace pattern in `clean_message()` once at module level
instead of calling `re.sub()` with a pattern string each time. Python already
caches compiled patterns, so this change is mostly about being explicit and
avoiding a cache lookup on every call.

### 2. One pass for the run summary (`models.py`)

`RunReport.summary` is called for text output, JSON output, and the exit code.
The old version walked the result list four separate times with four generator
expressions. I changed it to one loop with four counters.

For 100 results, 5,000 calls per run with `timeit`:

| Before (us per call) | After (us per call) |
|---|---:|
| 9.685 | 2.716 |

The counting rules are the same. A passed result counts as passed. A failed
`error` check counts as failed. A failed `warning` check counts as a warning. An
error status counts as an error. The total is still `len(results)`.

### 3. Case-insensitive preflight lookup with sets (`engine.py`)

Before a check runs, the engine asks two questions about the database: does the
table exist, and does the column exist? SQLite table and column names are case
insensitive, so the old code stored the raw table list and column list in a
cache, then used `any(t.lower() == table.lower() for t in tables)` for every
target. With many checks and many tables, that scans and lowercases the same
names again and again.

I changed the cache to store lowercase sets once per run. Each table name and
column name is lowercased once when it is cached. Each check then does a set
membership test, which is faster and simpler to read. The error messages and
the check order did not change, and the cache is still local to one
`run_checks()` call.

### 4. Fewer temporary lists in database introspection (`database.py`)

`list_tables()` and `table_columns()` used `cursor.fetchall()` and then built a
second list with a comprehension. I changed both methods to iterate the cursor
directly into the result list. The SQL is the same, the ordering is the same,
and the rule that hides only names starting with `sqlite_` is kept in Python.
The only change is that we do not create an extra intermediate list.

### 5. Shorter loop in `regex_match` (`rules/regex_match.py`)

`regex_match` streams rows, so the row loop is the hottest loop in the project.
I moved repeated lookups out of the loop: `ctx.sample_limit` is read once,
`db.time_exceeded` is bound once, and `samples.append` is bound once. I kept the
timeout check on every row on purpose. The spec requires a hard timeout, and a
test checks a very small limit. Skipping timeout checks to make the loop faster
would be the wrong trade-off.

### 6. Cache the allowed-key set per rule type during config validation (`config.py`)

For each `[[checks]]` entry, the old validator built a new allowed-key set,
added the rule's fields, and sorted it. Files often have several checks of the
same type. I now build the set and the sorted list once per rule type per load
and reuse them. The cache is local to `_validate_checks()`, so it is still safe
if a test registers a temporary rule. Unknown-key messages and the
"did you mean" suggestions stay the same.

### 7. Fewer output calls for `dcheck rules` (`cli.py`)

`dcheck rules` called `click.echo()` once for the header, once for a blank
line, and once for each rule. I now build the lines and call `click.echo()` one
time. The printed text is identical, but there are fewer write calls.

## What I did not change, and why

- I did not add caching across runs or global state. The spec keeps rules
  stateless, and a CLI process handles one run. Cross-run caching would add
  risk for almost no gain.
- I did not change the SQL queries to use different joins, indexes, or
  shortcuts. The spec says the database's own indexes decide speed, and the
  rule messages and failure counts must stay exact.
- I did not skips samples with a separate query, and I did not remove the
  `ORDER BY` or `LIMIT` from sample queries. Those queries only run when a
  check fails, and the output order is part of the expected result.
- I did not change the sample sanitizer's type order or the report layout.
  Those are user-visible behavior covered by exact tests.
- I did not add a third-party library. `click` is still the only runtime
  dependency. Several small Python changes were safer than a new dependency.

## Verification

I checked the changes with the same checks I used for the release:

- `python -m compileall -q src examples`: exit 0.
- `pytest -q`: 246 passed, 0 failed.
- Example run on `examples/shop.db`: exit 1, summary still
  `4 passed, 6 failed, 1 warning, 0 errors`.
- The before/after numbers above came from `timeit` on this machine. They are
  micro-benchmarks, so I report them as helper-level improvements, not as a
  promise about total run time.

## What I learned

The biggest lesson was to measure before changing code. Some code that looked
slow, like the report helpers, gave a real and repeatable improvement. Other
ideas, like moving work into caches across the program, would have made the code
harder to reason about for very little gain.

I also learned that optimization has to respect the project's safety rules. The
timeout check in `regex_match` costs time on every row, but removing it would
break a hard security requirement. In a data-quality tool, correctness and
predictable failure are more important than saving a small amount of CPU time.

Finally, the change I liked most was the set-based preflight cache. It did not
need a new library or a complex data structure. It just stored the data in the
shape the lookup needed, so the code became both shorter and easier to explain.

## Materials I referenced

- The project specification (`DCHECK_SPEC.md`, read from git history before it
  was removed from the repository), especially the rules for read-only access,
  timeouts, output format, and change policy.
- The issue files in `.gh-issues-tmp/` (#1 to #28) for the required behavior.
- The existing test suite and `README.md` for the expected commands and output.
- Python 3.12 standard library documentation for `timeit`, `re`, `sqlite3`,
  `pathlib`, and `str.isascii()`.
- PEP 8 and PEP 20 for basic style and simplicity reminders, mainly "Simple is
  better than complex" and "Readability counts".
