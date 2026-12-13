"""Tests for the released Steel Fault Triage artifact."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from inference import CREDIT, predict, read, validate
R=Path(__file__).resolve().parent
V=R/"verified-run"

class TriageTests(unittest.TestCase):
    def test_released_example(self):
        w=validate(read(V/"weights.json"))
        self.assertEqual(predict(w,read(V/"example.json"),.10),read(V/"example-result.json"))

    def test_abstention_has_stable_candidate(self):
        w=validate(read(V/"weights.json"));v=read(V/"example.json")
        a,b=predict(w,v,0),predict(w,v,1)
        self.assertEqual((a["class"],a["margin"]),(b["class"],b["margin"]))
        self.assertEqual(b["decision"],"review")

    def test_malformed_values_and_weights(self):
        w=read(V/"weights.json");x=read(V/"example.json")
        for v in (x[:-1],x[:-1]+[True],x[:-1]+[float("nan")]):
            with self.assertRaises(ValueError):predict(w,v)
        bad=copy.deepcopy(w); bad["forest"][0][0][2]=0
        with self.assertRaises(ValueError):validate(bad)

    def test_scores_and_selection(self):
        r=read(V/"evaluation.json");x=r["results"]["test"]
        self.assertEqual(x["compact"]["records"],r["splits"]["test"]["records"])
        self.assertEqual(x["float_agreement"],x["compact"]["records"])
        self.assertGreater(x["compact"]["macro_f1"],x["baseline"]["macro_f1"])
        self.assertLess(x["ranked"],x["compact"]["records"])
        self.assertLessEqual(x["ranked_correct"],x["ranked"])

    def test_cli_errors_and_credit(self):
        c=[sys.executable,str(R/"inference.py"),str(V/"weights.json"),str(V/"example.json")]
        p=subprocess.run(c,capture_output=True,text=True,check=True)
        self.assertIn(CREDIT,p.stderr)
        self.assertEqual(json.loads(p.stdout),read(V/"example-result.json"))
        q=subprocess.run(c+["--min-margin","2"],capture_output=True,text=True)
        self.assertEqual((q.returncode,q.stdout),(2,""))

    def test_all_splits_have_declared_classes(self):
        r=read(V/"evaluation.json")
        self.assertEqual(len({x["sha256"] for x in r["splits"].values()}),3)
        for part in r["splits"].values():
            self.assertEqual(len(part["counts"]),7)
            self.assertEqual(sum(part["counts"].values()),part["records"])
