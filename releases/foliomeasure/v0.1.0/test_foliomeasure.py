import json
from pathlib import Path
import tempfile
import unittest
from foliomeasure import dataset, float32, parse, predict

ROOT=Path(__file__).parent/"verified-run"

class Check(unittest.TestCase):
    def test_predict_real_row(self):
        m=json.loads((ROOT/"weights.json").read_text())
        self.assertEqual(predict(m,float32(parse((ROOT/"example.csv").read_text().strip().split(",")))),"W")
    def test_model_classes(self):
        self.assertEqual(len(json.loads((ROOT/"weights.json").read_text())["labels"]),12)
    def test_refusal_nonfinite(self):
        with self.assertRaises(ValueError):
            parse(["NaN"]*10)
    def test_refusal_width(self):
        with self.assertRaises(ValueError):
            parse(["1"]*9)
    def test_refusal_bad_archive(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"bad.zip";p.write_bytes(b"bad")
            with self.assertRaises(ValueError):
                dataset(p)
    def test_test_metrics(self):
        ev=json.loads((ROOT/"evaluation.json").read_text())
        self.assertEqual(ev["holdout"]["correct"],7991)
        self.assertEqual(ev["holdout"]["rows"],10437)
    def test_disclosed_rare_class_failure(self):
        ev=json.loads((ROOT/"evaluation.json").read_text())
        self.assertEqual(ev["holdout"]["per_label"]["B"],{"rows":5,"correct":0})
