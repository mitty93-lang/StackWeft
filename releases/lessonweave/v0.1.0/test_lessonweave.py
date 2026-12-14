import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import lessonweave as m
P=Path(__file__).parent;Z=P/"verified-run"
W=Z/"weights.json";I=Z/"example.json";R=Z/"example-plan.json";O=Z/"example-outcomes.json";C=Z/"example-choices.json"
class Lessons(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"lessonweave.py"),*map(str,a)],capture_output=True)
    def test_plan_cli(self):
        r=self.cli("plan",I);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_review_cli(self):
        r=self.cli("review",I,R,O,C);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Z/"example-review.json").read_bytes())
    def test_exact_receipt(self):
        r=json.loads(R.read_bytes());r["cohorts"][0]["estimated_mean"]=0.999
        with self.assertRaisesRegex(ValueError,"exact original"):
            m.follow(I.read_bytes(),W.read_bytes(),m.dump(r).encode(),O.read_bytes(),C.read_bytes())
    def test_choice_requires_hash(self):
        r=json.loads(C.read_bytes());r["plan_sha256"]="wrong"
        with self.assertRaisesRegex(ValueError,"exact plan"):
            m.follow(I.read_bytes(),W.read_bytes(),R.read_bytes(),O.read_bytes(),m.dump(r).encode())
    def test_choice_requires_every_cohort(self):
        r=json.loads(C.read_bytes());r["accepted_paths"].pop(next(iter(r["accepted_paths"])))
        self.assertRaises(ValueError,m.follow,I.read_bytes(),W.read_bytes(),R.read_bytes(),O.read_bytes(),m.dump(r).encode())
    def test_small_group_refused(self):
        d=json.loads(I.read_bytes());d[0]["measurements"]=d[0]["measurements"][:7]
        with self.assertRaisesRegex(ValueError,"8 to 2,000"):m.plan(m.dump(d).encode(),W.read_bytes())
    def test_outcome_count_mismatch(self):
        r=json.loads(O.read_bytes());r[next(iter(r))].pop()
        with self.assertRaisesRegex(ValueError,"outcome count"):
            m.follow(I.read_bytes(),W.read_bytes(),R.read_bytes(),m.dump(r).encode(),C.read_bytes())
    def test_no_identity_fields(self):
        d=json.loads(I.read_bytes());d[0]["measurements"][0]["name"]="unrecognized"
        self.assertRaisesRegex(ValueError,"four published fields",m.plan,m.dump(d).encode(),W.read_bytes())
    def test_nonfinite_rejected(self):
        d=json.loads(I.read_bytes());d[0]["measurements"][0]["goal_study"]=2
        self.assertRaisesRegex(ValueError,"numeric values",m.plan,m.dump(d).encode(),W.read_bytes())
    def test_review_is_aggregate_only(self):
        r=json.loads((Z/"example-review.json").read_bytes())
        self.assertTrue(all("measurements" not in x and "outcomes" not in x and x["rows"]>=8 for x in r["cohorts"]))
    def test_measured_heldout_contract(self):
        e=json.loads((Z/"evaluation.json").read_bytes())
        self.assertEqual(e["test_rows"],e["upstream_test_rows"]-e["heldout_overlap_removed"])
        self.assertGreater(e["train_rows"],100)
        self.assertEqual(e["train_rows"]+e["development_rows"],e["upstream_train_rows"])
    def test_model_shape_required(self):
        d=json.loads(W.read_bytes());d["fitted"]["coefficients"].pop()
        self.assertRaisesRegex(ValueError,"shape",m.validate,d)
if __name__=="__main__":unittest.main()
