import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import tracespindle as t
P=Path(__file__).parent;D=P/"verified-run"
I=D/"example.json";W=D/"weights.json";R=D/"example-trace.json"
class Traces(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(P/"tracespindle.py"),*map(str,a)],capture_output=True)
    def test_actual_trace_cli(self):
        r=self.cli("trace",I);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_actual_audit_cli(self):
        r=self.cli("audit",I,R);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(D/"example-audit.json").read_bytes())
    def test_trace_tamper_rejected(self):
        d=json.loads(R.read_bytes());d["events"][0]["model_class"]=2
        with tempfile.TemporaryDirectory() as d0:
            p=Path(d0)/"changed.json";p.write_text(t.dump(d))
            r=self.cli("audit",I,p);self.assertEqual(r.returncode,2);self.assertIn(b"mismatches",r.stderr)
    def test_order_strict(self):
        a=json.loads(I.read_bytes());a[1]["offset_seconds"]=a[0]["offset_seconds"]
        self.assertRaisesRegex(ValueError,"strictly increasing",t.trace,t.dump(a).encode(),W.read_bytes())
    def test_gap_indicator(self):
        a=json.loads(I.read_bytes());a=[a[0],a[1]];a[1]["offset_seconds"]=600
        d=t.trace(t.dump(a).encode(),W.read_bytes())
        self.assertIn("long_input_gap",d["events"][1]["review_flags"])
    def test_sensor_reads_not_emitted(self):
        d=json.loads(R.read_bytes())
        self.assertTrue(all(not (set(x)&set(t.FEATURES)) for x in d["events"]))
    def test_identity_fields_rejected(self):
        a=json.loads(I.read_bytes());a[0]["person_id"]="external"
        self.assertRaisesRegex(ValueError,"row contract",t.trace,t.dump(a).encode(),W.read_bytes())
    def test_unknown_model_field_rejected(self):
        w=json.loads(W.read_bytes());w["new_field"]=1
        self.assertRaisesRegex(ValueError,"model format",t.valid,w)
    def test_wrong_measurement_type(self):
        a=json.loads(I.read_bytes());a[0]["light_lux"]=True
        self.assertRaisesRegex(ValueError,"shape/range",t.trace,t.dump(a).encode(),W.read_bytes())
    def test_out_of_training_support_flag(self):
        a=json.loads(I.read_bytes());a[0]["light_lux"]=150000
        d=t.trace(t.dump(a).encode(),W.read_bytes());self.assertIn("light_lux",d["events"][0]["out_of_fit_features"])
    def test_actual_test_file_contract(self):
        d=json.loads((D/"evaluation.json").read_bytes());self.assertEqual(set(d["test"]),{"datatest.txt","datatest2.txt"})
        for r in d["test"].values():
            self.assertEqual(r["model"]["count"]+r["excluded_overlap"],r["source_count"])
            self.assertEqual(r["model"]["count"],r["light"]["count"])
    def test_artifact_fingerprints(self):
        d=json.loads(R.read_bytes());self.assertEqual(d["input_sha256"],t.sha(I.read_bytes()));self.assertEqual(d["weights_sha256"],t.sha(W.read_bytes()))
    def test_duplicate_json_key_fails(self):
        self.assertRaisesRegex(ValueError,"duplicate",t.parse,b'{"offset_seconds":0,"offset_seconds":1}')
if __name__=="__main__":unittest.main()
