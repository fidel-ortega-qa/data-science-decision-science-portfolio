from pathlib import Path
import tempfile
import unittest
from analisis import run

class SalesTests(unittest.TestCase):
    def test_duplicate_and_month(self):
        head="numero_facrura,fecha_compra,monto_total\n"
        row="1,01-10-2024,12.50\n"
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"sales.csv"; path.write_text(head+row)
            self.assertEqual(run(path)[0]["month"],"2024-10")
            path.write_text(head+row+row)
            with self.assertRaises(ValueError): run(path)
