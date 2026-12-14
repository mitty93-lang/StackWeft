import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import steadyrun as s
P=Path(__file__).parent
Z=P/"verified-run"
I=Z/"example.json"
W=Z/"weights.json"
R=Z/"example-result.json"
F=Z/"ridge-comparator.json"
class SteadyTests(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"steadyrun.py"),*map(str,a)],capture_output=True)
    def test_run_cli_exact(self):
        r=self.cli("run",I,"--max-terms",1000);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_check_cli_exact(self):
        r=self.cli("check",I,R);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Z/"example-check.json").read_bytes())
    def test_compare_cli_exact(self):
        r=self.cli("compare",I,F,"--max-terms",1000);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Z/"example-comparison.json").read_bytes())
        self.assertTrue(json.loads(r.stdout)["different"])
    def test_budget_rejected(self):
        r=self.cli("run",I,"--max-terms",179);self.assertEqual(r.returncode,2); self.assertIn(b"budget",r.stderr)
    def test_nominal_budget_boundary(self):
        self.assertEqual(s.run(I.read_bytes(),W.read_bytes(),180)["dot_products"]["terms"],180)
    def test_malformed_shape(self):
        d=json.loads(W.read_bytes());d["matrix"][0].pop()
        self.assertRaisesRegex(ValueError,"affine coefficients",s.valid,d)
    def test_extra_feature(self):
        d=json.loads(I.read_bytes());d[0]["features"]["new"]=1
        self.assertRaisesRegex(ValueError,"feature contract",s.run,s.dmp(d).encode(),W.read_bytes(),1000)
    def test_fails_nonfinite(self):
        b=I.read_bytes().replace(b'"length_in":',b'"length_in": NaN, "unused":',1)
        self.assertRaises(ValueError,s.run,b,W.read_bytes(),1000)
    def test_bad_receipt(self):
        d=json.loads(R.read_bytes());d["predictions"][0]["class"]="invented"
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"receipt";p.write_text(s.dmp(d))
            r=self.cli("check",I,p);self.assertEqual(r.returncode,2);self.assertIn(b"differs",r.stderr)
    def test_fit_makes_disjoint(self):
        d=json.loads((Z/"evaluation.json").read_bytes());fit=set(d["fit_makes"]);dev=set(d["development_makes"]);test=set(d["test_makes"])
        self.assertTrue(fit and dev and test);self.assertFalse(fit&dev or fit&test or dev&test)
    def test_operator_injection_schema_rejected(self):
        x=json.loads(W.read_bytes());x["operators"]=["foreign-code"]
        self.assertRaisesRegex(ValueError,"model format",s.valid,x)
    def test_actual_duplicate_id_fails(self):
        a=json.loads(I.read_bytes());a[1]["id"]=a[0]["id"]
        self.assertRaisesRegex(ValueError,"row ID",s.run,s.dmp(a).encode(),W.read_bytes(),1000)
if __name__=="__main__":unittest.main()
