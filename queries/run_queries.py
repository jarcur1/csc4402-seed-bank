"""Run the project's test queries read-only and print each result as a plain-text table."""

import argparse
import sqlite3
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
QUERIES_FILE = REPO_ROOT / "queries" / "test_queries.sql"
DEFAULT_DATABASE = REPO_ROOT / "database" / "seedbank.db"


def load_queries(path):
    """Split the SQL file into statements, keeping each statement's leading comments."""
    blocks = []
    buffer = ""
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        buffer += line
        if sqlite3.complete_statement(buffer):
            blocks.append(buffer)
            buffer = ""
    if buffer.strip():
        blocks.append(buffer)
    return blocks


def query_title(block):
    for line in block.splitlines():
        stripped = line.strip()
        if stripped.startswith("-- Query ") and ":" in stripped:
            return stripped[2:].strip()
    return "(untitled query)"


def render_table(columns, rows):
    headers = [str(column[0]) for column in columns]
    cells = [
        ["NULL" if value is None else str(value) for value in row] for row in rows
    ]
    widths = [len(header) for header in headers]
    for row in cells:
        for index, value in enumerate(row):
            widths[index] = max(widths[index], len(value))

    def format_row(values):
        padded = [value.ljust(widths[index]) for index, value in enumerate(values)]
        return "  ".join(padded).rstrip()

    lines = [format_row(headers), "  ".join("-" * width for width in widths)]
    lines.extend(format_row(row) for row in cells)
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Run the test queries against the seed bank database."
    )
    parser.add_argument(
        "--database",
        type=Path,
        default=DEFAULT_DATABASE,
        help="path to the SQLite database (default: database/seedbank.db)",
    )
    args = parser.parse_args()

    database = args.database.resolve()
    if not database.is_file():
        print(f"error: database file not found: {args.database}", file=sys.stderr)
        return 1

    blocks = load_queries(QUERIES_FILE)
    if len(blocks) != 5:
        print(
            f"error: expected 5 queries in {QUERIES_FILE}, found {len(blocks)}",
            file=sys.stderr,
        )
        return 1

    try:
        connection = sqlite3.connect(f"{database.as_uri()}?mode=ro", uri=True)
        try:
            for block in blocks:
                cursor = connection.execute(block)
                rows = cursor.fetchall()
                print()
                print(query_title(block))
                print(render_table(cursor.description, rows))
                print(f"({len(rows)} rows)")
        finally:
            connection.close()
    except sqlite3.Error as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
