import csv
from pathlib import Path
import tempfile
import unittest
import duckdb
from warehouse import ROOT, create_warehouse, export_reports


class OlapTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.connection = create_warehouse(ROOT / "data/orders.csv", ":memory:")

    def tearDown(self):
        self.connection.close()
        self.folder.cleanup()

    def test_cube_reconciles_every_aggregation_level(self):
        result = export_reports(self.connection, self.folder.name)
        self.assertEqual(result["totals"]["orders"], 720)
        for level in range(8):
            rows = [r for r in result["cube"] if r["grouping_level"] == level]
            self.assertEqual(sum(r["orders"] for r in rows), 720)
            self.assertEqual(sum(r["revenue_cents"] for r in rows), result["totals"]["revenue_cents"])

    def test_rollup_and_growth(self):
        result = export_reports(self.connection, self.folder.name)
        self.assertEqual(len(result["growth"]), 12)
        self.assertIsNone(result["growth"][0]["growth_pct"])
        self.assertEqual(len(result["rollup"]), 18)  # 12 meses + 4 trimestres + año + total

    def test_star_schema_has_no_orphan_facts(self):
        count = self.connection.execute("SELECT count(*) FROM sales").fetchone()[0]
        self.assertEqual(count, 720)

    def test_duplicate_fact_fails_instead_of_double_counting(self):
        with (ROOT / "data/orders.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.reader(f))
        source = Path(self.folder.name) / "duplicate.csv"
        with source.open("w", encoding="utf-8", newline="") as f:
            csv.writer(f).writerows(rows + [rows[1]])
        with self.assertRaises(duckdb.ConstraintException):
            create_warehouse(source, ":memory:")


if __name__ == "__main__":
    unittest.main()
