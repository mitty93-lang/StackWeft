import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import suitemill as s
P=Path(__file__).parent;D=P/"verified-run"
I=D/"example.json";M=D/"example-suite.json";Q=D/"example-predictions.json";R=D/"example-result.json";W=D/"weights.json"
class Suite(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"suitemill.py"),*map(str,a)],capture_output=True)
    def test_predict_cli_exact(self):
        r=self.cli("predict",I);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,Q.read_bytes())
    def test_run_cli_exact(self):
        r=self.cli("run",M,Q);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_verify_cli_exact(self):
        r=self.cli("verify",M,Q,R);self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,(D/"example-verify.json").read_bytes())
    def test_fail_gate_returns_distinct_exit(self):
        m=json.loads(M.read_bytes());n=next(iter(m["requirements"]));m["requirements"][n]["mae_limit"]=0
        with tempfile.TemporaryDirectory() as p:
            g=Path(p)/"stricter.json";g.write_text(s.dump(m));r=self.cli("run",g,Q,"--require-pass")
            self.assertEqual(r.returncode,3,r.stderr);self.assertEqual(json.loads(r.stdout)["status"],"fail")
    def test_missing_case_refused(self):
        q=json.loads(Q.read_bytes());q["records"].pop()
        self.assertRaisesRegex(ValueError,"prediction count",s.run,M.read_bytes(),s.dump(q).encode())
    def test_misaligned_id_refused(self):
        q=json.loads(Q.read_bytes());q["records"][0]["id"]="unexpected"
        self.assertRaisesRegex(ValueError,"unexpected prediction",s.run,M.read_bytes(),s.dump(q).encode())
    def test_duplicate_case_refused(self):
        q=json.loads(Q.read_bytes());q["records"][1]["id"]=q["records"][0]["id"]
        self.assertRaisesRegex(ValueError,"duplicate prediction",s.run,M.read_bytes(),s.dump(q).encode())
    def test_tamper_invalidates_receipt(self):
        r=json.loads(R.read_bytes());r["cases"][0]["absolute_error"]=1e6
        self.assertRaisesRegex(ValueError,"exact predictions",s.check,M.read_bytes(),Q.read_bytes(),s.dump(r).encode())
    def test_wrong_input_fingerprint(self):
        d=json.loads(Q.read_bytes());d["input_sha256"]="0"*64
        self.assertRaisesRegex(ValueError,"anchor mismatch",s.run,M.read_bytes(),s.dump(d).encode())
    def test_numeric_policy_type(self):
        m=json.loads(M.read_bytes());m["requirements"][next(iter(m["requirements"]))]["minimum_cases"]=True
        self.assertRaisesRegex(ValueError,"review gate",s.run,s.dump(m).encode(),Q.read_bytes())
    def test_feature_contract(self):
        x=json.loads(I.read_bytes());x[0]["measurements"]["invented"]=0
        self.assertRaisesRegex(ValueError,"exact five",s.predict,s.dump(x).encode(),W.read_bytes())
    def test_real_heldout_counts_and_fingerprints(self):
        e=json.loads((D/"evaluation.json").read_bytes());r=json.loads(R.read_bytes());self.assertEqual(e["heldout_count"],len(r["cases"]))
        self.assertEqual(r["manifest_sha256"],s.sha(M.read_bytes()));self.assertEqual(r["weights_sha256"],s.sha(W.read_bytes()))
    def test_duplicate_json_key_refused(self):
        self.assertRaisesRegex(ValueError,"duplicate",s.parse,b'{"id":"a","id":"b"}')
    def test_group_coverage_guard(self):
        m=json.loads(M.read_bytes());group=next(iter(m["requirements"]));m["requirements"][group]["minimum_cases"]=5000
        x=s.run(s.dump(m).encode(),Q.read_bytes());self.assertIn("insufficient_cases",x["groups"][group]["conditions"])
if __name__=="__main__":unittest.main()
