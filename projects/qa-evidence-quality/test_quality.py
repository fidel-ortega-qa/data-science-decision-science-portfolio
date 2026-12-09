import csv
from pathlib import Path
import unittest
from quality import analyze, summarize


class TestInventory(unittest.TestCase):
    def setUp(self):
        self.source = Path(__file__).parent / "data/cases.csv"
        with self.source.open(encoding="utf-8", newline="") as handle:
            self.rows = list(csv.DictReader(handle))

    def test_reviewed_snapshot(self):
        result = analyze(self.source)
        self.assertEqual(sum(v["cases"] for v in result.values()), 191)
        self.assertEqual(sum(v["tracked"] for v in result.values()), 143)
        self.assertEqual(sum(v["missing"] for v in result.values()), 16)
        self.assertEqual(result["urban_lunch_mobile"]["pass"], 127)
        self.assertEqual(result["grocers_first_name"]["recorded"], 0)
        self.assertIsNone(result["routes_address_design"]["recorded_share"])

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            summarize(self.rows + self.rows[:1])

    def test_unrecognized_status_rejected(self):
        self.rows[0]["raw_status"] = "MAYBE"
        with self.assertRaises(ValueError):
            summarize(self.rows)

    def test_design_rows_cannot_have_outcomes(self):
        self.rows[-1]["raw_status"] = "APROBADA"
        with self.assertRaises(ValueError):
            summarize(self.rows)

    def test_missing_source_rejected(self):
        with self.assertRaises(ValueError):
            summarize(r for r in self.rows if r["suite"] != "grocers_first_name")

    def test_reported_failure_is_not_missing(self):
        self.rows[0]["raw_status"] = "FALLIDA"
        result = summarize(self.rows)["urban_lunch_mobile"]
        self.assertEqual((result["fail"], result["pass"], result["missing"]), (1, 126, 6))
