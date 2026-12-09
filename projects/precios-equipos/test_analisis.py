from pathlib import Path
import tempfile
import unittest
from analisis import run

class PriceTests(unittest.TestCase):
    def test_group_validation(self):
        header="Brand,Item ID,Ram(Gb),StoraGe(Gb),Price(Rs),Processor speed(GHz), Touch ,Color ,Weight,DisplAy size(Inch)\n"
        sample="B,A,4,32,100,2,no,black,1,14\nB,A,8,64,125,2,no,red,1,14\n"
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"sample.csv"; path.write_text(header+sample)
            with self.assertRaises(ValueError): run(path)
            path.write_text(header+sample+sample.replace(",A,",",B,").replace(",100,",",110,"))
            self.assertEqual(run(path)["held_out_groups"],2)
