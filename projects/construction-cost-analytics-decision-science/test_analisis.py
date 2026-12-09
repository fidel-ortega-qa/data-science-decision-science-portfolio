from pathlib import Path
import tempfile
import unittest
from analisis import estimate
from decimal import Decimal

class BudgetTests(unittest.TestCase):
    def test_exposure(self):
        result=estimate([(2,40),(1,20)],Decimal(".10"))
        self.assertEqual(result["largest_line_plus_10pct_index"],108)
        self.assertEqual(result["uniform_discount_index"],90)
    def test_zero_budget(self):
        with self.assertRaises(ValueError): estimate([(1,0)],Decimal(0))
