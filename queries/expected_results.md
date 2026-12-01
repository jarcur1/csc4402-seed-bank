# Five seed-bank queries: reproducible expected results

Run `queries/test_queries.sql` from the repository root against the untouched `database/seedbank.db`. The results below use Luke's generator with seed **4402** and reference date **2026-11-29**. The seasonal window is **2026-06-02 inclusive to 2026-08-31 exclusive**, the low-germination cutoff is **strictly below 80%**, and recipient tracing selects **lot 1**. These values are literal inputs in the SQL so reruns do not depend on today's date. All dates use `YYYY-MM-DD`.

## Execute and reproduce

Python 3.11+ with SQLite 3.37+ is sufficient; no SQLite command-line shell or third-party package is needed. From the repository root, first run `python3 -m unittest discover -s tests -v`. Then run the following command with `database/seedbank.db`. It prints each result as a Markdown table, in the order below:

```sh
python3 - database/seedbank.db <<'PY'
from pathlib import Path
import sqlite3
import sys

statements = [part.strip() for part in Path('queries/test_queries.sql').read_text().split(';') if part.strip()]
assert len(statements) == 5
with sqlite3.connect(sys.argv[1]) as connection:
    for number, statement in enumerate(statements, 1):
        cursor = connection.execute(statement)
        columns = [column[0] for column in cursor.description]
        rows = cursor.fetchall()
        print(f'Query {number} ({len(rows)} rows)')
        print('| ' + ' | '.join(columns) + ' |')
        print('|' + '|'.join(['---'] * len(columns)) + '|')
        for row in rows:
            print('| ' + ' | '.join('NULL' if value is None else str(value) for value in row) + ' |')
        print()
PY
```

For a fresh-database check, generate to a **new** path with `python3 scripts/generate_data.py --database database/seedbank-query-check.db --seed 4402 --reference-date 2026-11-29` and repeat the command above with `database/seedbank-query-check.db`. The generator refuses to overwrite an existing file. Run the queries before using the CLI to change either database. The inventory view reports current balances; it does not reconstruct stock as of a past date.

## Query 1: Available stock below the variety target

The `variety_stock` view counts only available lots, retains varieties with no lots, and already subtracts posted stock consumption. `available_seeds < stock_target_seeds` excludes a variety exactly at its target. Each variety appears once.

| variety_id | crop_name | variety_name | stock_target_seeds | available_seeds | shortfall_seeds |
|---|---|---|---|---|---|
| 1 | Bean | Blue Lake | 5000 | 1769 | 3231 |
| 5 | Pepper | California Wonder | 100 | 0 | 100 |
| 6 | Pepper | Jalapeno | 100 | 0 | 100 |
| 3 | Tomato | Cherokee Purple | 100 | 0 | 100 |

Four rows. Cherokee Purple has no lot; Jalapeno's held and retired lots do not count; California Wonder's available lot is depleted. Roma, exactly at target, is absent.

## Query 2: Low germination on each lot's latest test

`ROW_NUMBER` chooses the latest test for each lot by date, then by highest `test_id` for same-day ties. The fraction is evaluated before rounding the displayed percentage. Untested lots have no measured rate and are omitted.

| lot_id | crop_name | variety_name | test_id | tested_on | seeds_tested | seeds_germinated | germination_pct |
|---|---|---|---|---|---|---|---|
| 1 | Bean | Blue Lake | 3 | 2026-04-03 | 20 | 10 | 50.0 |
| 9 | Lettuce | Buttercrunch | 8 | 2026-04-03 | 20 | 15 | 75.0 |

Two rows. Lot 2's latest tied-date test is 90%, lot 8 is exactly 80%, and untested lot 3 is not labeled low.

## Query 3: Most-distributed varieties during the season

The date filter is applied to distribution headers before summing item quantities. Joining each item to its source lot groups multiple lots under one variety. A distribution with two lots of the same variety contributes both quantities, but only one to `distribution_count`.

| variety_id | seeds_distributed | crop_name | variety_name | distribution_count |
|---|---|---|---|---|
| 1 | 314 | Bean | Blue Lake | 13 |
| 2 | 65 | Bean | Provider | 13 |
| 5 | 60 | Pepper | California Wonder | 1 |
| 8 | 25 | Lettuce | Buttercrunch | 1 |

Four rows, ordered by distributed seeds descending and then variety ID. Transactions before the start and on or after the end are excluded.

## Query 4: Recipients of selected lot 1

The lot filter is on `distribution_item`, so a different lot in the same distribution is not shown. Every matching line is retained to show repeat recipients, dates, and issued quantities.

| lot_id | member_id | member_name | distribution_id | distributed_on | seeds_issued |
|---|---|---|---|---|---|
| 1 | 1 | Synthetic Member 7990 | 1 | 2026-05-23 | 40 |
| 1 | 1 | Synthetic Member 7990 | 2 | 2026-06-02 | 30 |
| 1 | 1 | Synthetic Member 7990 | 3 | 2026-06-07 | 20 |
| 1 | 2 | Synthetic Member 7836 | 4 | 2026-06-12 | 10 |
| 1 | 3 | Synthetic Member 9167 | 5 | 2026-06-17 | 18 |
| 1 | 4 | Synthetic Member 1432 | 6 | 2026-06-22 | 18 |
| 1 | 5 | Synthetic Member 7761 | 7 | 2026-06-27 | 17 |
| 1 | 6 | Synthetic Member 6668 | 8 | 2026-07-02 | 16 |
| 1 | 1 | Synthetic Member 7990 | 9 | 2026-07-07 | 16 |
| 1 | 2 | Synthetic Member 7836 | 10 | 2026-07-12 | 19 |
| 1 | 3 | Synthetic Member 9167 | 11 | 2026-07-17 | 20 |
| 1 | 4 | Synthetic Member 1432 | 12 | 2026-07-22 | 10 |
| 1 | 5 | Synthetic Member 7761 | 13 | 2026-07-27 | 16 |
| 1 | 6 | Synthetic Member 6668 | 14 | 2026-08-01 | 19 |
| 1 | 9 | Synthetic Member 7545 | 17 | 2026-09-10 | 35 |

Fifteen distribution lines across seven distinct members. Traceability spans all dates, independent of the selected season in query 3.

## Query 5: Overdue, unfinished grow-outs

Only `assigned` and `in_progress` assignments due **before** the fixed reference date qualify. A due date equal to the reference date is not overdue; `completed` and `cancelled` are terminal states. An unissued assignment may have no source lot, represented by `NULL`.

| assignment_id | crop_name | variety_name | grower_name | status | assigned_on | due_on | days_overdue | source_lot_id |
|---|---|---|---|---|---|---|---|---|
| 1 | Lettuce | Black Seeded Simpson | Synthetic Grower 8486 | assigned | 2026-04-23 | 2026-11-19 | 10 | NULL |
| 2 | Lettuce | Black Seeded Simpson | Synthetic Grower 8486 | in_progress | 2026-04-23 | 2026-11-24 | 5 | 8 |

Two rows. Assignment 3 is due on the reference date; assignment 4 is later; assignments 5 and 6 are completed and cancelled.

## Report summary

Five read-only SQL queries answer operational questions about inventory shortages, latest germination quality, seasonal demand, lot-recipient traceability, and unfinished overdue grow-outs. The default synthetic dataset produces four low-stock varieties, two low-germination lots, a four-variety seasonal ranking led by Blue Lake (314 seeds), fifteen distribution lines for lot 1 across seven members, and two overdue assignments. Fixed inputs and stable tie-break ordering make the sample outcomes reproducible on a freshly generated database.
