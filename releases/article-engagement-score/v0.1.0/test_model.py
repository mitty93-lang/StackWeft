import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as m

ROOT=Path(__file__).parent/"verified-run"


class ModelTests(unittest.TestCase):
    def test_sample(self):
        output=subprocess.check_output([sys.executable,"inference.py",str(ROOT/"example.json")])
        self.assertEqual(json.loads(output),m.read(ROOT/"example-result.json"))

    def test_feature_types_and_nonfinite(self):
        row=m.read(ROOT/"example.json");w=m.validate(m.read(ROOT/"weights.json"))
        for v in (True,-1,1.4,float("inf"),float("nan")):
            with self.subTest(v=v),self.assertRaises(ValueError):
                m.score(w,dict(row,n_tokens_title=v))

    def test_distinct_frozen_splits(self):
        r=m.read(ROOT/"evaluation.json")
        self.assertEqual(len({v["sha256"] for v in r["metrics"].values()}),3)
        self.assertEqual(r["metrics"]["test"]["rows"],8507)

    def test_model_tradeoff_and_selection(self):
        r=m.read(ROOT/"evaluation.json")
        hold=r["metrics"]["test"]
        self.assertGreater(hold["model"]["ap"],hold["linear_baseline"]["ap"])
        self.assertLess(hold["model"]["auc"],hold["linear_baseline"]["auc"])
        self.assertEqual(r["metrics"]["validation"]["model"]["ap"],max(x["ap"] for x in r["validation_grid"]))

    def test_bad_weight_vector(self):
        w=m.read(ROOT/"weights.json")
        with self.assertRaises(ValueError):
            m.validate(dict(w,weights=[1]))
