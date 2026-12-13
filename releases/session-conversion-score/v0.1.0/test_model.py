"""Artifact qualification for StackWeft Session Conversion Score."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from inference import ATTR,KEYS,probability,read,validate

ROOT=Path(__file__).resolve().parent
V=ROOT/"verified-run"

class ConversionTests(unittest.TestCase):
    def test_example_and_credits(self):
        c=[sys.executable,str(ROOT/"inference.py"),str(V/"weights.json"),str(V/"example.json")]
        p=subprocess.run(c,check=True,capture_output=True,text=True)
        self.assertIn(ATTR,p.stderr)
        self.assertEqual(json.loads(p.stdout),read(V/"example-result.json"))

    def test_no_target_feature(self):
        w=validate(read(V/"weights.json"))
        self.assertEqual(tuple(w["features"]),KEYS)
        self.assertNotIn("Revenue",w["features"])
        self.assertNotIn("PageValues",w["features"])

    def test_invalid_values(self):
        w=validate(read(V/"weights.json"));x=read(V/"example.json")
        for patch in ({"Administrative":True},{"Informational":1.5},{"ProductRelated_Duration":float("nan")},{"bad":1}):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                probability(w,{**x,**patch})

    def test_structure_and_no_nan_scores(self):
        w=validate(read(V/"weights.json"))
        self.assertTrue(0<=probability(w,dict.fromkeys(KEYS,0))<=1)
        bad=copy.deepcopy(w);bad["breakpoints"][0]=[1,1]
        with self.assertRaises(ValueError):validate(bad)

    def test_split_and_baseline_evidence(self):
        ev=read(V/"evaluation.json")
        splits=[set(r["months"]) for r in ev["splits"].values()]
        self.assertEqual(sum(map(len,splits)),len(set.union(*splits)))
        self.assertEqual(set(ev["splits"]["test"]["months"]),{"Nov","Dec"})
        r=ev["results"]["test"]
        self.assertEqual(r["compact"]["records"],ev["splits"]["test"]["records"])
        self.assertEqual(r["compact"]["records"],4725)
        self.assertLess(r["max_score_delta"],0.00002)
        self.assertLess(r["log_linear"]["brier"],r["compact"]["brier"])

    def test_cli_rejects_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"bad.json";p.write_text('{"Administrative":1,"Administrative":2}')
            r=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(V/"weights.json"),str(p)],capture_output=True)
            self.assertEqual((r.returncode,r.stdout),(2,b""))
