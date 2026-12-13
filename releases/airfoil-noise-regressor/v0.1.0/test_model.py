"""MIT. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as i

D=Path(__file__).parent
R=D/"verified-run"

class Tests(unittest.TestCase):
    def setUp(self):
        self.m=i.validate(i.read(R/"weights.json"))
        self.x=i.read(R/"example.json")
        self.e=i.read(R/"evaluation.json")

    def test_real_example(self):
        self.assertAlmostEqual(i.infer(self.m,self.x),i.read(R/"example-result.json")["estimate_db"],places=10)

    def test_run_entrypoint(self):
        result=subprocess.check_output([sys.executable,str(D/"inference.py"),str(R/"weights.json"),str(R/"example.json")])
        self.assertEqual(json.loads(result),i.read(R/"example-result.json"))

    def test_reject_bad_vectors(self):
        for x in (self.x[:-1],[0]+self.x[1:],[float("nan")]+self.x[1:]):
            with self.assertRaises(ValueError):i.infer(self.m,x)

    def test_no_unbounded_extrapolation(self):
        with self.assertRaisesRegex(ValueError,"distant"):
            i.infer(self.m,[1e-50]+self.x[1:])

    def test_reject_invalid_artifact(self):
        m=copy.deepcopy(self.m);m["weights"].pop()
        with self.assertRaises(ValueError):i.validate(m)
        m=copy.deepcopy(self.m);m["scale"][0]=0
        with self.assertRaises(ValueError):i.validate(m)

    def test_receipt(self):
        r=self.e
        self.assertEqual(sum(x["records"] for x in r["split"].values()),1503)
        self.assertEqual(sum(x["settings"] for x in r["split"].values()),106)
        self.assertEqual(len(set(x["sha256"] for x in r["split"].values())),3)
        self.assertLess(r["test"]["float32"]["mae"],r["test"]["linear"]["mae"])
        self.assertLess(r["validation"]["max_delta_db"],0.00001)
