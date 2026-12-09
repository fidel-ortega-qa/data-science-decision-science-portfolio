from contextlib import closing
import csv
import sqlite3
import tempfile
import unittest
from pathlib import Path

from warehouse import SIGNALS, export, load, summarize


class WarehouseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "input.csv"
        self.database = self.root / "dw.sqlite"
        self.rows = [("period_1", 1, "1"), ("period_1", 1, "2"), ("period_2", 1, "9"),
                     ("period_2", 2, ""), ("period_2", 2, "bad"), ("period_2", 2, "inf")]

    def write(self, rows):
        with self.source.open("w", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["period", "month", *SIGNALS])
            writer.writerows([[p, m, *([v]*len(SIGNALS))] for p,m,v in rows])

    def test_sparse_chunks_and_weighting(self):
        self.write(self.rows)
        load(self.database, *summarize(self.source, chunksize=2))
        with closing(sqlite3.connect(self.database)) as db:
            mean = db.execute("SELECT mean_value FROM v_monthly WHERE month=1 AND signal='dig_1'").fetchone()[0]
            self.assertAlmostEqual(mean, 4)
            empty = db.execute("SELECT mean_value FROM v_monthly WHERE month=2 AND signal='dig_1'").fetchone()[0]
            self.assertIsNone(empty)
        audit = export(self.database, self.root)
        self.assertEqual((audit["source_rows"], audit["invalid_cells"], audit["missing_cells"]), (6, 22, 11))

    def test_retry_replaces_snapshot_with_matching_counts(self):
        self.write(self.rows)
        for _ in range(2):
            load(self.database, *summarize(self.source, chunksize=20))
        self.assertEqual(export(self.database, self.root)["groups"], 3)

    def test_invalid_dimensions_rejected(self):
        for period, month in [("period_1", 13), ("unknown", 1), ("period_1", 1.5)]:
            with self.subTest(period=period, month=month):
                self.write([(period, month, "1")])
                with self.assertRaises(ValueError):
                    summarize(self.source)


if __name__ == "__main__":
    unittest.main()
