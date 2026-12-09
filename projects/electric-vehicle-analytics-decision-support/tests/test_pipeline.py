import json
import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import build, prepare, summarize


def fixture():
    return pd.DataFrame({
        "DOL Vehicle ID": ["private-id-a", "private-id-b", "private-id-c", "private-id-d"],
        "State": ["WA", "WA", "CA", "WA"], "County": ["Alpha", "Alpha", "Beta", None],
        "Electric Vehicle Type": ["Battery Electric Vehicle (BEV)"] * 3 + ["Plug-in Hybrid Electric Vehicle (PHEV)"],
        "Electric Range": [0, 120, 150, None], "Model Year": [2021, 2017, 2019, 2023]})


class TestRegistration(unittest.TestCase):
    def test_scope_and_unknown_range(self):
        data, stats = prepare(fixture())
        self.assertEqual(stats["other_states"], 1)
        self.assertEqual(stats["known_range"], 1)
        self.assertEqual(stats["range_zero"], 1)
        self.assertEqual(stats["range_null"], 1)
        self.assertEqual(stats["unknown_county"], 1)
        self.assertIsNone(stats["positive_msrp"])
        agg = summarize(data, ["type"]).set_index("type")
        self.assertEqual(agg.loc["BEV", "median_known_miles"], 120)
        self.assertEqual(agg.loc["BEV", "range_coverage"], 0.5)
        self.assertTrue(pd.isna(agg.loc["PHEV", "median_known_miles"]))

    def test_duplicate_id_and_invalid_type(self):
        for column, value in [("DOL Vehicle ID", "private-id-a"), ("Electric Vehicle Type", "OTHER")]:
            raw = fixture()
            raw.loc[1, column] = value
            with self.assertRaises(ValueError):
                prepare(raw)

    def test_no_washington_or_negative_range(self):
        with self.assertRaises(ValueError):
            prepare(fixture().assign(State="CA"))
        raw = fixture()
        raw.loc[0, "Electric Range"] = -10
        with self.assertRaises(ValueError):
            prepare(raw)

    def test_reconcile_aggregates_and_avoid_identifiers(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            source = folder / "synthetic.csv"
            target = folder / "results"
            fixture().to_csv(source, index=False)
            build(source, target)
            self.assertEqual(json.loads((target / "quality.json").read_text())["in_washington"], 3)
            for csv_file in target.glob("*.csv"):
                self.assertEqual(pd.read_csv(csv_file).registrations.sum(), 3)
            for path in target.glob("*"):
                self.assertNotIn("private-id-", path.read_text(encoding="utf-8"))
            self.assertNotIn("__COUNTIES__", (target / "dashboard.html").read_text(encoding="utf-8"))
