import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import pairverdict as p
P=Path(__file__).parent;D=P/"verified-run"
X=D/"example.json";W=D/"weights.json";Q=D/"example-predictions.json";G=D/"example-truth.json";K=D/"example-policy.json";R=D/"example-audit.json"
class Audit(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(P/"pairverdict.py"),*map(str,args)],capture_output=True)
    def test_predict_cli_exact(self):
        r=self.cli("predict",X);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,Q.read_bytes())
    def test_audit_cli_exact(self):
        r=self.cli("audit",G,Q,K);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_verify_cli_exact(self):
        r=self.cli("verify",G,Q,K,R);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(D/"example-verify.json").read_bytes())
    def test_tampered_report_refused(self):
        r=json.loads(R.read_bytes());r["correct"]["candidate"]+=1
        with tempfile.TemporaryDirectory() as t:
            x=Path(t)/"r";x.write_text(p.dump(r));r=self.cli("verify",G,Q,K,x)
            self.assertEqual(r.returncode,2);self.assertIn(b"differs",r.stderr)
    def test_misaligned_id_refused(self):
        a=json.loads(G.read_bytes());a[0]["id"]="not-in-model-results"
        self.assertRaisesRegex(ValueError,"unmatched",p.audit,p.dump(a).encode(),Q.read_bytes(),K.read_bytes())
    def test_duplicate_outcome_refused(self):
        a=json.loads(G.read_bytes());a[1]["id"]=a[0]["id"]
        self.assertRaisesRegex(ValueError,"truth ID",p.audit,p.dump(a).encode(),Q.read_bytes(),K.read_bytes())
    def test_incomplete_model_refused(self):
        a=json.loads(Q.read_bytes());a["records"].pop()
        self.assertRaisesRegex(ValueError,"cohort size",p.audit,G.read_bytes(),p.dump(a).encode(),K.read_bytes())
    def test_discordance_accounting(self):
        a=json.loads(R.read_bytes());r=a["paired"]
        self.assertEqual(sum(r.values()),a["count"])
        self.assertEqual(r["both_correct"]+r["candidate_only"],a["correct"]["candidate"])
        self.assertEqual(r["both_correct"]+r["raw_only"],a["correct"]["raw"])
    def test_false_precision_not_generated(self):
        a=json.loads(R.read_bytes());self.assertNotIn("p_value",a)
        self.assertTrue(all(n["count"]>=25 for n in a["classes"]))
    def test_threshold_flags_support(self):
        a=json.loads(K.read_bytes());a["min_support"]=150
        r=p.audit(G.read_bytes(),Q.read_bytes(),p.dump(a).encode())
        self.assertTrue(all("low_support" in g["conditions"] for g in r["classes"]))
    def test_invalid_model_inputs(self):
        a=json.loads(X.read_bytes());a[0]["ink_hex"]="not-256-bits"
        self.assertRaisesRegex(ValueError,"64 lower-case hex",p.prediction,p.dump(a).encode(),W.read_bytes())
    def test_duplicate_json_keys(self):
        self.assertRaisesRegex(ValueError,"duplicate JSON key",p.parse,b'{"id":"a","id":"b"}')
    def test_fingerprints_match(self):
        a=json.loads(R.read_bytes())
        self.assertEqual((a["truth_sha256"],a["predictions_sha256"],a["policy_sha256"]),tuple(p.sha(x.read_bytes()) for x in (G,Q,K)))
    def test_fit_has_no_hash_equal_holdout(self):
        w=json.loads(W.read_bytes())
        self.assertFalse({x[0] for x in w["fit_refs"]}&{x["ink_hex"] for x in json.loads(X.read_bytes())})
if __name__=="__main__":unittest.main()
