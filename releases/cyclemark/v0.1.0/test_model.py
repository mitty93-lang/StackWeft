import json
from pathlib import Path
import subprocess
import sys
import unittest
from inference import KEYS,predict,validate
D=Path(__file__).resolve().parent/"verified-run"
def read(n):return json.loads((D/n).read_text())
class TestModel(unittest.TestCase):
    def test_real_example(self):
        self.assertEqual(predict(validate(read("weights.json")),read("example.json")),read("example-result.json"))
    def test_cli(self):
        cmd=[sys.executable,str(D.parent/"inference.py"),str(D/"example.json")]
        self.assertEqual(json.loads(subprocess.check_output(cmd)),read("example-result.json"))
    def test_isolation(self):
        e=read("evaluation.json");a,b,c=map(set,e["groups"])
        self.assertFalse(a&b or a&c or b&c);self.assertEqual(e["rows"],[109,46,54])
    def test_baseline(self):
        e=read("evaluation.json");self.assertLess(e["holdout"]["mae"],e["train_validation_median_baseline"]["mae"])
    def test_no_erp(self):
        self.assertEqual(read("weights.json")["features"],list(KEYS))
        with self.assertRaises(ValueError):predict(validate(read("weights.json")),read("example.json")|{"ERP":23})
    def test_credits(self):
        self.assertEqual(read("weights.json")["attribution"],"Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC")
