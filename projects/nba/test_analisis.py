from pathlib import Path
import tempfile
import unittest
from analisis import run

class CoverageTests(unittest.TestCase):
    def test_pairwise_denominator(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"nba.csv"; path.write_text("G,AST,PTS,TRB\n1,1,2,\n2,2,4,3\n3,3,6,6\n")
            result=run(path)
            self.assertEqual(result["indicators"]["TRB"]["pairs"],2)
            self.assertEqual(result["indicators"]["PTS"]["pearson_g"],1)
