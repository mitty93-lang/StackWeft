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
    def setUp(self):self.m=i.validate(i.read(R/"weights.json"));self.x=i.read(R/"example.json");self.e=i.read(R/"evaluation.json")

    def test_real_example(self):
        self.assertEqual(i.estimate(self.m,self.x),i.read(R/"example-result.json"))

    def test_inference_cli(self):
        cmd=[sys.executable,str(ROOT/"inference.py"),str(R/"weights.json"),str(R/"example.json")]
        self.assertEqual(json.loads(subprocess.check_output(cmd)),i.read(R/"example-result.json"))

    def test_bad_inputs(self):
        for x in (self.x[:-1],["other"]+self.x[1:],self.x[:1]+[True]+self.x[2:]):
            with self.assertRaises(ValueError):i.estimate(self.m,x)

    def test_invalid_model(self):
        m=copy.deepcopy(self.m);m["coefficients"][0]=99999
        with self.assertRaises(ValueError):i.validate(m)
        m=copy.deepcopy(self.m);m["radius"]=-1
        with self.assertRaises(ValueError):i.validate(m)

    def test_calibration_and_test_counts(self):
        r=self.e
        self.assertEqual(r["partitions"]["calibration"]["records"],646)
        self.assertEqual(len({v["sha256"] for v in r["partitions"].values()}),4)
        self.assertEqual(sum(x["covered"] for x in r["test"]["coverage_by_group"].values()),r["test"]["covered"])
        self.assertEqual(sum(x["total"] for x in r["test"]["coverage_by_group"].values()),r["test"]["records"])

    def test_inference_interval_units(self):
        r=i.estimate(self.m,self.x)
        self.assertAlmostEqual(r["upper_rings"]-r["estimated_rings"],self.m["radius"])
        self.assertAlmostEqual(r["estimated_rings"]-r["lower_rings"],self.m["radius"])
