# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from inference import load, predict
from verify import verify, ROOT

BASE=ROOT.parent


class Tests(unittest.TestCase):
    def test_full_replay(self):
        self.assertEqual(verify()["test"]["records"],58)

    def test_held_out_beats_declared_baseline(self):
        r=json.loads((ROOT/"evaluation.json").read_text())
        self.assertLess(verify()["test"]["mae_mpg"],r["linear_test_baseline"]["mae_mpg"])

    def test_real_example_cli(self):
        r=subprocess.run([sys.executable,str(BASE/"inference.py"),str(ROOT/"weights.json"),
                          str(ROOT/"example.json")],capture_output=True,text=True,check=True)
        row=json.loads((ROOT/"example.json").read_text())
        self.assertEqual(json.loads(r.stdout)["predicted_mpg"],round(predict(load(ROOT/"weights.json"),row),6))

    def test_bad_weight_payload(self):
        w=json.loads((ROOT/"weights.json").read_text())
        w["coefficients"]="AA=="
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"weights.json"
            p.write_text(json.dumps(w))
            with self.assertRaisesRegex(ValueError,"coefficient count"):
                load(p)

    def test_invalid_numbers_and_unseen_year(self):
        model=load(ROOT/"weights.json")
        row=json.loads((ROOT/"example.json").read_text())
        for candidate in ([*row[:3],float("nan"),*row[4:]], [*row[:5],83,row[6]], [True,*row[1:]]):
            with self.subTest(candidate=candidate), self.assertRaises(ValueError):
                predict(model,candidate)

    def test_optimization_verified(self):
        r=json.loads((ROOT/"evaluation.json").read_text())
        self.assertEqual(r["coefficient_bytes"]["float64"],2*r["coefficient_bytes"]["float32"])
        self.assertLess(r["max_validation_prediction_delta_mpg"],0.0001)
