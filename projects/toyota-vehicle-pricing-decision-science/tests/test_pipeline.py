import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from pipeline import clean_catalogue, evaluate, build


def fixture():
    return pd.DataFrame({
        "model": ["Hilux", "Hilux Fleet", "Vios", "Prius", "RAV4 HEV"],
        "price": [5_000, 4_000, 1_000, 2_000, 3_000],
        "seats": ["5", "5", "-", "5", "5"],
        "engine_displacement": ["1,600", "1,400", "998", "1,500", "1,600"],
        "dimensions": ["4,500 x 1,700 x 1,600"] * 5,
        "wheelbase": ["2,800", "2,800", "2,500", "-", "2,700"]})


class TestCatalogue(unittest.TestCase):
    def test_parsing_and_family_group(self):
        data = clean_catalogue(fixture())
        self.assertEqual(data.displacement.iloc[0], 1600)
        self.assertEqual(data.width.iloc[0], 1700)
        self.assertTrue(np.isnan(data.seats.iloc[2]))
        self.assertEqual(data.family.iloc[0], data.family.iloc[1])

    def test_invalid_price_and_duplicates(self):
        for column, value in [("price", "-"), ("model", "Hilux")]:
            raw = fixture().astype("string")
            raw.loc[1, column] = value
            with self.assertRaises(ValueError):
                clean_catalogue(raw)

    def test_baseline_excludes_sibling_trim(self):
        data = clean_catalogue(fixture())
        predictions, scores = evaluate(data)
        self.assertEqual(predictions.loc[0, "median_baseline"], 2000)
        self.assertEqual(predictions.loc[1, "median_baseline"], 2000)
        self.assertTrue(np.isfinite(scores[["mae", "rmse", "r2"]]).all().all())

    def test_file_to_dashboard(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            path = directory / "synthetic.csv"
            fixture().to_csv(path, index=False)
            target = directory / "output"
            build(path, target)
            self.assertEqual(json.loads((target / "quality.json").read_text())["rows"], 5)
            html = (target / "dashboard.html").read_text(encoding="utf-8")
            self.assertNotIn("__CATALOGUE__", html)
            self.assertIn("Hilux", html)
