import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import reviewmantle as m
P=Path(__file__).parent;D=P/"verified-run"
I=D/"example.json";Q=D/"example-dossier.json";C=D/"example-decisions.json";R=D/"example-review.json";W=D/"weights.json"
class Docket(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"reviewmantle.py"),*map(str,a)],capture_output=True)
    def test_dossier_cli_exact(self):
        d=json.loads(Q.read_bytes());r=self.cli("dossier",I,d["first_month"],d["last_month"])
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,Q.read_bytes())
    def test_adjudicate_cli_exact(self):
        r=self.cli("adjudicate",I,Q,C);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_tampered_dossier_refused(self):
        d=json.loads(Q.read_bytes());d["rows"][0]["estimate_ppm"]=1
        self.assertRaisesRegex(ValueError,"exact input/model",m.adjudicate,I.read_bytes(),W.read_bytes(),m.dump(d).encode(),C.read_bytes())
    def test_unresolved_cannot_accept(self):
        x=json.loads(I.read_bytes());d=json.loads(Q.read_bytes());first=d["first_month"];x.pop(first)
        xb=m.dump(x).encode();bb=m.dump(m.dossier(xb,W.read_bytes(),first,first)).encode()
        c={"dossier_sha256":m.sha(bb),"reviewer_label":"worked-example-only","decisions":{first:{"action":"accept","reason":"supported_by_observation"}}}
        self.assertRaisesRegex(ValueError,"cannot be accepted",m.adjudicate,xb,W.read_bytes(),bb,m.dump(c).encode())
    def test_explicit_every_decision(self):
        c=json.loads(C.read_bytes());c["decisions"].pop(next(iter(c["decisions"])))
        self.assertRaisesRegex(ValueError,"explicit decision",m.adjudicate,I.read_bytes(),W.read_bytes(),Q.read_bytes(),m.dump(c).encode())
    def test_hash_bound_reviewer_file(self):
        c=json.loads(C.read_bytes());c["dossier_sha256"]="0"*64
        self.assertRaisesRegex(ValueError,"fingerprint",m.adjudicate,I.read_bytes(),W.read_bytes(),Q.read_bytes(),m.dump(c).encode())
    def test_cannot_accept_inconsistent_reason(self):
        c=json.loads(C.read_bytes());k=next(k for k,v in c["decisions"].items() if v["action"]=="accept");c["decisions"][k]["reason"]="outside_tolerance"
        self.assertRaisesRegex(ValueError,"reason must match",m.adjudicate,I.read_bytes(),W.read_bytes(),Q.read_bytes(),m.dump(c).encode())
    def test_bad_dates_fail(self):
        self.assertRaisesRegex(ValueError,"YYYY-MM",m.date,"2006-00")
    def test_quality_days_required(self):
        i=json.loads(I.read_bytes());i[next(iter(i))]["observed_days"]=0
        self.assertRaisesRegex(ValueError,"day count",m.hist,m.dump(i).encode())
    def test_model_is_causal_in_time(self):
        x=json.loads(I.read_bytes());d=json.loads(Q.read_bytes());key=d["first_month"]
        orig=m.dossier(I.read_bytes(),W.read_bytes(),key,key)["rows"][0]
        reduced={k:v for k,v in x.items() if k<key}
        repl=m.dossier(m.dump(reduced).encode(),W.read_bytes(),key,key)["rows"][0]
        self.assertEqual(orig["estimate_ppm"],repl["estimate_ppm"]);self.assertIsNone(repl["measured"])
    def test_missing_prior_history_flag(self):
        x=json.loads(I.read_bytes());d=json.loads(Q.read_bytes());key=d["first_month"];x.pop(m.iso(m.date(key)-12))
        r=m.dossier(m.dump(x).encode(),W.read_bytes(),key,key)["rows"][0]
        self.assertIn("incomplete_measured_history",r["conditions"]);self.assertIsNone(r["estimate_ppm"])
    def test_split_measured_pre_site_change(self):
        e=json.loads((D/"evaluation.json").read_bytes())
        self.assertEqual((e["test_first"],e["test_last"],e["heldout_count"]),("2006-01","2021-12",192))
    def test_duplicate_keys_fail(self):
        self.assertRaisesRegex(ValueError,"duplicate",m.hist,b'{"2006-01":{},"2006-01":{}}')
    def test_model_validates_coefficient_shape(self):
        w=json.loads(W.read_bytes());w["fit"]["coefficients"].pop();self.assertRaisesRegex(ValueError,"fit dimensions",m.weights,w)
if __name__=="__main__":unittest.main()
