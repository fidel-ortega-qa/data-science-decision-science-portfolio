import tempfile
import unittest
from pathlib import Path
import pandas as pd

from validate_attrition import align, CODES, evaluate, SIGNALS


class AttritionTests(unittest.TestCase):
    def test_labels_disjoint_and_future_features_excluded(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            labels, records = [], []
            for period in range(1,7):
                for code in CODES:
                    ident = f"p{period}c{code}"
                    labels.append({"ID":ident,"period":f"period_{period}","attrition":code})
                    for m in (11,12):
                        if code == 5 and m == 11:
                            continue
                        records.append({"ID":ident,"period":f"period_{period}","month":m,
                            **{sig:12345 if m == 12 else code for sig in SIGNALS}})
            raw, outcomes = root/"digital.csv", root/"universe.csv"
            pd.DataFrame(labels).to_csv(outcomes,index=False)
            pd.DataFrame(records).to_csv(raw,index=False)
            aligned = align(raw,outcomes)
            self.assertEqual(len(aligned),36)
            self.assertNotIn("ID",aligned)
            self.assertEqual(aligned["source_record"].sum(),30)
            self.assertLess(aligned.dig_8.max(),12345)
            stats = evaluate(aligned)
            self.assertEqual((stats["training_rows"],stats["validation_rows"]),(30,6))
            self.assertEqual(sum(map(sum,stats["models"]["balanced_logistic"]["confusion_matrix_actual_by_predicted"])),6)
            pd.DataFrame(labels + [labels[0]]).to_csv(outcomes,index=False)
            with self.assertRaises(ValueError):
                align(raw,outcomes)


if __name__ == "__main__":
    unittest.main()
