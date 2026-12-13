# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import json, math, sys, subprocess, unittest
from pathlib import Path
from inference import load, classify, log_features
R=Path(__file__).resolve().parent
V=R/"verified-run"
class MailSiftTests(unittest.TestCase):
    def test_example(self):
        value=json.loads((V/"example.json").read_text())
        self.assertEqual(classify(value,load()),json.loads((V/"example-result.json").read_text()))
    def test_cli(self):
        r=subprocess.run([sys.executable,str(R/"inference.py"),str(V/"example.json")],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),json.loads((V/"example-result.json").read_text()))
    def test_metrics(self):
        e=json.loads((V/"evaluation.json").read_text())
        self.assertEqual((e["tn"],e["fp"],e["fn"],e["tp"]),(488,18,39,297))
        self.assertEqual(e["splits"][-1]["rows"],842)
        self.assertAlmostEqual(e["test_f1"],2*297/(2*297+18+39),places=12)
    def test_reject_short_and_boolean(self):
        for x in ([],[False]+[0.0]*56):
            with self.assertRaises(ValueError): log_features(x)
    def test_reject_nonfinite(self):
        with self.assertRaises(ValueError): log_features([math.inf]+[0.0]*56)
    def test_reject_bad_range(self):
        with self.assertRaises(ValueError): log_features([101]+[0.0]*56)
