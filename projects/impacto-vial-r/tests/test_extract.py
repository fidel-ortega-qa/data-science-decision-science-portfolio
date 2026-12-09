import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from aggregate import aggregate


class ExtractionTests(unittest.TestCase):
    def test_filter_then_deduplicate(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            raw = p / "source.csv"
            raw.write_text(
                "ID,Start_Time,State,Severity\n"
                "A-1,2022-01-01 12:23:34,OH,3\n"
                "A-1,2022-01-01 12:23:34,OH,4\n"
                "A-2,2022-01-01 12:23:34,XX,3\n"
                "A-2,2022-02-01 11:00:00,OH,1\n"
                "A-3,2022-22-01 11:00:00,OH,3\n",
                encoding="utf8")
            checks = aggregate(raw, p / "out")
            self.assertEqual(dict(checks), dict(input_rows=5, kept=2, duplicate_id=1, invalid=2))
            with (p / "out" / "state_month_severity.csv").open() as f:
                self.assertEqual(list(csv.reader(f))[1:], [["OH","2022-01","3","1"],["OH","2022-02","1","1"]])


if __name__ == "__main__":
    unittest.main()
