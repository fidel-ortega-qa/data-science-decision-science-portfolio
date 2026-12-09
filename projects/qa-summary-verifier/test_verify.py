from pathlib import Path
import unittest
from verify import evaluate, read

ROOT = Path(__file__).resolve().parent


class VerificationTests(unittest.TestCase):
    def test_labeled_cases(self):
        facts = read(ROOT / "data/facts.json")
        for case in read(ROOT / "data/benchmark.json"):
            with self.subTest(id=case["id"]):
                errors, rendered = evaluate(case["candidate"], facts)
                self.assertEqual(not errors, case["accept"])
                self.assertEqual(bool(rendered), case["accept"])

    def test_reject_whole_mixed_report(self):
        facts = read(ROOT / "data/facts.json")
        candidates = read(ROOT / "data/benchmark.json")
        valid = candidates[0]["candidate"]["claims"][0]
        errors, rendered = evaluate({"claims": [valid, dict(valid, value=-15)]}, facts)
        self.assertTrue(errors)
        self.assertEqual(rendered, [])

    def test_untrusted_keys_do_not_crash(self):
        facts = read(ROOT / "data/facts.json")
        raw = {"suite": [], "metric": {}, "scope": "historical_workbook", "value": 13}
        self.assertTrue(evaluate({"claims": [raw]}, facts)[0])
