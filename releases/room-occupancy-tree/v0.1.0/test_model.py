"""MIT. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as i

ROOT=Path(__file__).parent
R=ROOT/"verified-run"

class Tests(unittest.TestCase):
    def setUp(self):
        self.m=i.validate(i.read(R/"weights.json"));self.x=i.read(R/"example.json")
        self.e=i.read(R/"evaluation.json")

    def test_real_sample(self):
        self.assertEqual(bool(i.classify(self.m,self.x)),i.read(R/"example-result.json")["occupied"])

    def test_cli(self):
        ret=subprocess.check_output([sys.executable,str(ROOT/"inference.py"),str(R/"weights.json"),str(R/"example.json")])
        self.assertEqual(json.loads(ret),i.read(R/"example-result.json"))

    def test_bad_inputs(self):
        for x in (self.x[:-1],[False]+self.x[1:],[float("inf")]+self.x[1:]):
            with self.assertRaises(ValueError):i.classify(self.m,x)

    def test_loop_and_unreachable_rejected(self):
        m=copy.deepcopy(self.m);m["nodes"][0][2]=0
        with self.assertRaises(ValueError):i.validate(m)
        m=copy.deepcopy(self.m);m["nodes"].append([1])
        with self.assertRaises(ValueError):i.validate(m)

    def test_benchmark_arithmetic(self):
        x=self.e["test"]["tree"]
        self.assertEqual(x["records"],x["tp"]+x["tn"]+x["fp"]+x["fn"])
        self.assertEqual(x["correct"],x["tp"]+x["tn"])
        self.assertEqual(x,self.e["test"]["single_light"])

    def test_days_and_quantization(self):
        d=[set(self.e["splits"][k]["days"]) for k in ("train","validation","test")]
        self.assertFalse(d[0]&d[1] or d[1]&d[2] or d[0]&d[2])
        self.assertEqual(self.e["validation"]["threshold_agreement"],self.e["splits"]["validation"]["records"])
