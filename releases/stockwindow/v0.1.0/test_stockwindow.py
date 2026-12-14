import json
from pathlib import Path
import tempfile
import unittest
from stockwindow import basis, forecast, load, review

R=Path(__file__).parent/"verified-run"
class Checks(unittest.TestCase):
    def test_real_example(self):
        m=json.loads((R/"weights.json").read_text())
        e=json.loads((R/"example.json").read_text())
        self.assertEqual(review(m,e["recent"],e["stock"],e["arriving"],e["buffer"])["review_quantity"],25)
    def test_bounded_nonnegative_forecast(self): self.assertEqual(forecast({"weights":[-1]*6},[0]*12),0)
    def test_no_orders(self): self.assertEqual(review({"weights":[10,0,0,0,0,0]},[0]*12,1,0,0)["orders_placed"],0)
    def test_malformed(self):
        for row in ([1]*11,[True]*12,[-1]*12):
            with self.assertRaises(ValueError): basis(row)
    def test_invalid_inventory(self):
        with self.assertRaises(ValueError): review({"weights":[1]*6},[0]*12,-1,0,0)
    def test_bad_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"wrong.zip";p.write_bytes(b'wrong')
            with self.assertRaises(ValueError): load(p)
    def test_chronology(self):
        e=json.loads((R/"evaluation.json").read_text())
        self.assertEqual(e["holdout"]["windows"],2433)
        self.assertLess(e["holdout"]["mae"]["ridge"],e["holdout"]["mae"]["previous_four_weeks"])
