"""MIT; Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as i

ROOT=Path(__file__).parent
RUN=ROOT/"verified-run"

class Tests(unittest.TestCase):
    def setUp(self):
        self.m=i.validate(i.read(RUN/"weights.json"))
        self.x=i.read(RUN/"example.json")
        self.r=i.read(RUN/"evaluation.json")

    def test_real_sample(self):
        self.assertEqual(i.classify(self.m,self.x),i.read(RUN/"example-result.json")["class"])

    def test_cli(self):
        out=subprocess.check_output([sys.executable,str(ROOT/"inference.py"),str(RUN/"weights.json"),str(RUN/"example.json")])
        self.assertEqual(json.loads(out),i.read(RUN/"example-result.json"))

    def test_bad_input(self):
        for x in (self.x[:-1],[True]+self.x[1:],[float("inf")]+self.x[1:]):
            with self.assertRaises(ValueError):i.classify(self.m,x)

    def test_metadata(self):
        m=copy.deepcopy(self.m);m["coef"][0].pop()
        with self.assertRaises(ValueError):i.validate(m)
        m=copy.deepcopy(self.m);m["scale"][0]=0
        with self.assertRaises(ValueError):i.validate(m)

    def test_receipt(self):
        a=self.r["test"]["float32"]; c=a["confusion"]
        self.assertEqual(sum(map(sum,c)),a["records"])
        self.assertEqual(sum(row[n] for n,row in enumerate(c)),a["correct"])
        f=sum(2*row[n]/(sum(row)+sum(o[n] for o in c)) for n,row in enumerate(c))/len(c)
        self.assertEqual(round(f,8),a["macro_f1"])
        self.assertEqual(self.r["validation"]["decisions_agree"],self.r["splits"]["validation"]["records"])

    def test_splits(self):
        self.assertEqual(sum(x["records"] for x in self.r["splits"].values()),self.r["source"]["unique_usable"])
        self.assertEqual(len({x["sha256"] for x in self.r["splits"].values()}),3)
