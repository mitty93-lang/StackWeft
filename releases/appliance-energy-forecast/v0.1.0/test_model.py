"""Qualification checks for StackWeft Appliance Energy Forecast."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

from inference import ATTR, estimate, features, read, validate

ROOT=Path(__file__).resolve().parent
RUN=ROOT/"verified-run"


class EnergyTests(unittest.TestCase):
    def test_example(self):
        weights=validate(read(RUN/"weights.json"))
        x=features(read(RUN/"example.json"))
        self.assertEqual(estimate(weights,x),read(RUN/"example-result.json")["forecast_wh"])

    def test_cli(self):
        p=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(RUN/"weights.json"),str(RUN/"example.json")],
                         check=True,capture_output=True,text=True)
        self.assertEqual(json.loads(p.stdout),read(RUN/"example-result.json"))
        self.assertIn(ATTR,p.stderr)

    def test_malformed_inputs(self):
        original=read(RUN/"example.json")
        for item in ([],{**original,"recent_wh":[0,1,2]}, {**original,"recent_wh":[0,1,2,float("nan")]},
                     {**original,"observed_at":"2016-05-02 10:01:00"}):
            with self.subTest(item=item), self.assertRaises(ValueError):
                features(item)

    def test_unreachable_and_backward_branch(self):
        for mark in (0,2):
            weights=copy.deepcopy(read(RUN/"weights.json"))
            if mark:
                weights["trees"][0].append([0])
            else:
                weights["trees"][0][0][2]=0
            with self.assertRaises(ValueError):
                validate(weights)

    def test_chronology_and_baselines(self):
        ev=read(RUN/"evaluation.json")
        p=ev["partitions"]
        self.assertLess(p["train"]["last_target"],p["validation"]["first_target"])
        self.assertLess(p["validation"]["last_target"],p["test"]["first_target"])
        m=ev["results"]["test"]
        self.assertEqual(p["test"]["records"],3853)
        self.assertEqual(m["compact"]["records"],p["test"]["records"])
        self.assertLess(m["compact"]["mae_wh"],m["persistence"]["mae_wh"])
        self.assertLess(m["max_compact_deviation_wh"],0.1)

    def test_candidate_selection_and_compaction(self):
        ev=read(RUN/"evaluation.json")
        winner=min(ev["candidate_trials"],key=lambda r:(r["float_validation"]["mae_wh"],r["trees"],r["depth"]))
        self.assertEqual(winner["trees"],ev["model"]["trees"])
        b=ev["leaf_value_storage"]
        self.assertEqual(b["integer_leaf_bytes"]*2,b["float_leaf_bytes"])
