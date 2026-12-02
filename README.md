# CSC4402: Community Seed Bank Database

Group: Sheps

Members: Jordan Arcuri, Michael(Trey) Menasco, Luke Broussard, Joseph Pena, and Owen Gaspard

AI was used to help write this README.md

An SQLite database and command-line application for a community seed bank; all data is synthetic and everything uses only the Python standard library.

## Requirements

Python 3.11 or later. Its bundled SQLite (3.37 or later) is enough: no packages and no database server are needed.

Run every command from the repository root after cloning. On Windows, use `py -3` instead of `python` if `python` is not on your PATH.

```sh
python -c "import sys, sqlite3; print(sys.version.split()[0], sqlite3.sqlite_version)"
```

## Mount the database

The included `database/seedbank.db` is already populated and ready to use.

To build a fresh copy with identical data, generate it to a new filename:

```sh
python scripts/generate_data.py --database database/seedbank-demo.db
```

The target must be a new filename; the generator never overwrites an existing file.

For an empty database with only the schema:

```sh
python -m app.db database/seedbank-empty.db
```

## Run the application

```sh
python -m app.cli --database database/seedbank-demo.db
```

The CLI writes to the database it opens, so use the generated copy and leave `database/seedbank.db` unchanged for the queries.

Menu: `1` Inventory, `2` Germination tests, `3` Distributions, `4` Grow-out coordination. `0` goes back or exits.

## Test the database

```sh
python queries/run_queries.py
```

This prints the results of the five queries in `queries/test_queries.sql` against `database/seedbank.db`, read-only. To run them against another copy:

```sh
python queries/run_queries.py --database database/seedbank-demo.db
```

The five queries check: varieties below their stock target, lots whose latest germination test is under 80%, seeds distributed per variety in the 2026-06-02 to 2026-08-30 season, every distribution of lot 1, and overdue grow-out assignments as of 2026-11-29.
