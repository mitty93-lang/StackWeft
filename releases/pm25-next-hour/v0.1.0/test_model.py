"""Replay real station-hour examples against the complete public weights."""
import json
import math
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import inference as m

HERE=Path(__file__).parent
RUN=HERE/"verified-run"


class RealModel(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w=m.load_weights(RUN/"weights.json")
        cls.examples=json.loads((RUN/"holdout-examples.json").read_text())

    def test_measured_examples(self):
        self.assertEqual(len(self.examples),120)
        self.assertEqual(len({r["station"] for r in self.examples}),12)
        for r in self.examples:
            self.assertEqual(m.score(self.w,r["input"]),r["result"])

    def test_missing_measurements(self):
        real=[r for r in self.examples if None in r["input"].values()]
        self.assertTrue(real)
        for r in real:
            self.assertTrue(math.isfinite(m.score(self.w,r["input"])["pm25_next_hour_ug_m3"]))

    def test_input_validation(self):
        for k,v in [("pm_now",None),("pm_1h_ago",-1),("rain",True),("hour",24),("pressure",float("nan"))]:
            fields=self.examples[0]["input"]|{k:v}
            with self.subTest(k=k),self.assertRaises(ValueError):
                m.score(self.w,fields)

    def test_reject_cyclic_tree(self):
        w=dict(self.w,trees=[[[0,10,False,0,1],[0]]])
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"weights.json"
            p.write_text(json.dumps(w))
            with self.assertRaises(ValueError):
                m.load_weights(p)

    def test_scorecard(self):
        t=json.loads((RUN/"evaluation.json").read_text())
        self.assertEqual(t["counts"]["test"],101824)
        self.assertEqual(sum(x["records"] for x in t["test"]["stations"].values()),101824)
        self.assertLess(t["test"]["model"]["mae"],t["test"]["persistence"]["mae"])
        self.assertLess(t["test"]["model"]["rmse"],t["test"]["persistence"]["rmse"])

    def test_cli(self):
        x=subprocess.run([sys.executable,str(HERE/"inference.py"),str(RUN/"example.json")],
                         check=True,capture_output=True)
        self.assertEqual(json.loads(x.stdout),json.loads((RUN/"example-result.json").read_text()))
