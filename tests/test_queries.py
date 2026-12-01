"""Acceptance cases for the five submitted read-only queries."""

from pathlib import Path
import sqlite3
import unittest


ROOT = Path(__file__).resolve().parents[1]


class QueryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sql = (ROOT / "queries" / "test_queries.sql").read_text()
        cls.queries = [part.strip() for part in sql.split(";") if part.strip()]
        assert len(cls.queries) == 5, "Submit exactly five SQL statements"

    def setUp(self):
        self.conn = sqlite3.connect(ROOT / "database" / "seedbank.db")
        self.addCleanup(self.conn.close)

    def rows(self, index):
        return self.conn.execute(self.queries[index]).fetchall()

    def test_low_stock_includes_zero_available_and_excludes_exact_target(self):
        rows = self.rows(0)
        ids = [row[0] for row in rows]
        self.assertIn(3, ids)  # No lots
        self.assertIn(5, ids)  # Depleted lot
        self.assertIn(6, ids)  # Held and retired lots only
        self.assertNotIn(4, ids)  # Exactly at target
        self.assertEqual(len(ids), len(set(ids)))

    def test_latest_test_uses_tie_break_and_strict_threshold(self):
        ids = [row[0] for row in self.rows(1)]
        self.assertIn(1, ids)  # Latest same-day result is 50%
        self.assertIn(9, ids)  # 75%
        self.assertNotIn(2, ids)  # Latest same-day result is 90%
        self.assertNotIn(8, ids)  # Exactly 80%
        self.assertNotIn(3, ids)  # Untested
        self.assertEqual(len(ids), len(set(ids)))

    def test_season_ranking_uses_quantities_and_exclusive_end(self):
        rows = self.rows(2)
        self.assertEqual([row[0] for row in rows], [1, 2, 5, 8])
        self.assertEqual([row[1] for row in rows], sorted((row[1] for row in rows), reverse=True))

    def test_traceability_returns_every_line_for_lot_one_only(self):
        rows = self.rows(3)
        self.assertEqual(len(rows), 15)
        self.assertEqual(len({row[1] for row in rows}), 7)
        self.assertTrue(all(row[0] == 1 for row in rows))

    def test_overdue_excludes_due_today_and_terminal_assignments(self):
        self.assertEqual([row[0] for row in self.rows(4)], [1, 2])


if __name__ == "__main__":
    unittest.main()
