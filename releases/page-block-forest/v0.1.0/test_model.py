"""MIT. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as i

ROOT=Path(__file__).parent; R=ROOT/"verified-run"

class Tests(unittest.TestCase):
    def setUp(self):
        self.m=i.validate(i.read(R/"weights.json")); self.x=i.read(R/"example.json")
        self.r=i.read(R/"evaluation.json")

    def test_real_vector(self):
        self.assertEqual(i.CLASSES[i.classify(self.m,self.x)],i.read(R/"example-result.json")["class"])

    def test_cli(self):
        cmd=[sys.executable,str(ROOT/"inference.py"),str(R/"weights.json"),str(R/"example.json")]
        self.assertEqual(json.loads(subprocess.check_output(cmd)),i.read(R/"example-result.json"))

    def test_bad_inputs(self):
        for x in (self.x[:-1],[float("nan")]+self.x[1:],[True]+self.x[1:]):
            with self.assertRaises(ValueError):i.classify(self.m,x)

    def test_bad_tree(self):
        q=copy.deepcopy(self.m); q["forest"][0][0][2]=0
        with self.assertRaises(ValueError):i.validate(q)

    def test_receipt_counts_and_metrics(self):
        m=self.r["test"]["compact"]; a=m["matrix"]
        self.assertEqual(sum(map(sum,a)),m["records"])
        self.assertEqual(sum(row[n] for n,row in enumerate(a)),m["correct"])
        f=sum(2*row[n]/(sum(row)+sum(o[n] for o in a)) for n,row in enumerate(a))/len(a)
        self.assertEqual(round(f,8),m["macro_f1"])

    def test_quantization(self):
        self.assertEqual(self.r["validation"]["decisions_agree"],self.r["splits"]["validation"]["records"])
        self.assertEqual(self.r["leaf_bytes"]["binary64"],4*self.r["leaf_bytes"]["uint16"])
