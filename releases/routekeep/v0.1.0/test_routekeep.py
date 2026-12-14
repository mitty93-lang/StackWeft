import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import routekeep as k
P=Path(__file__).parent;D=P/"verified-run"
I=D/"example.json";W=D/"weights.json";F=D/"example-forecast.json";R=D/"example-review.json";O=D/"example-observations.json"
A="2006-12";B="2008-03"
class Routes(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(P/"routekeep.py"),*map(str,args)],capture_output=True)
    def test_forecast_cli_exact(self):
        r=self.cli("forecast",I,A,B);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,F.read_bytes())
    def test_review_cli_exact(self):
        r=self.cli("review",I,F,O);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,R.read_bytes())
    def test_valid_fit_route_visible(self):
        f=json.loads(F.read_bytes());self.assertTrue(any(x["route"]=="model" for x in f["rows"]))
    def test_missing_inputs_route_correctly(self):
        f=json.loads(F.read_bytes());reasons={x["cause"]:x["route"] for x in f["rows"]}
        self.assertEqual(reasons["current_month_missing"],"seasonal_reference")
        self.assertEqual(reasons["missing_model_lags"],"persistence")
    def test_override_disables_model_and_explains(self):
        r=self.cli("forecast",I,A,B,"--reference-only");d=json.loads(r.stdout)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertNotIn("model",[x["route"] for x in d["rows"]]);self.assertIn("explicit_reference_only",[x["cause"] for x in d["rows"]])
    def test_strict_missing_current_abstains(self):
        r=self.cli("forecast",I,A,B,"--strict-current");d=json.loads(r.stdout)
        self.assertTrue(any(x["route"]=="abstain" and x["estimate"] is None for x in d["rows"]))
        q=k.review(I.read_bytes(),W.read_bytes(),r.stdout,O.read_bytes())
        self.assertTrue(any(x["route"]=="abstain" and x["signed_error"] is None for x in q["rows"]))
    def test_no_future_window_inputs(self):
        a=json.loads(I.read_bytes());d=json.loads(F.read_bytes());origin=d["rows"][0]["origin"]
        f0=k.forecast(I.read_bytes(),W.read_bytes(),origin,origin,"model_allowed")
        later={u:v for u,v in a.items() if u<=origin}
        f1=k.forecast(k.dump(later).encode(),W.read_bytes(),origin,origin,"model_allowed")
        self.assertEqual(f0["rows"],f1["rows"])
    def test_unsupported_stays_at_persistence(self):
        i=k.idx(A);w=json.loads(W.read_bytes());raw={i-2:-1.,i-1:-1.,i:8.}
        x=k.select(w,raw,i,"model_allowed");self.assertEqual((x["route"],x["cause"]),("persistence","outside_fit_support"))
    def test_Tamper_refused(self):
        d=json.loads(F.read_bytes());d["rows"][0]["route"]="invented"
        self.assertRaisesRegex(ValueError,"receipt replay",k.review,I.read_bytes(),W.read_bytes(),k.dump(d).encode(),O.read_bytes())
    def test_extraneous_outcome_refused(self):
        d=json.loads(O.read_bytes());d["2030-01"]=2
        self.assertRaisesRegex(ValueError,"extraneous",k.review,I.read_bytes(),W.read_bytes(),F.read_bytes(),k.dump(d).encode())
    def test_duplicate_observation_rejected(self):
        self.assertRaisesRegex(ValueError,"duplicate",k.values,b'{"2000-01":0,"2000-01":1}')
    def test_historical_holdout_date_cut(self):
        d=json.loads((D/"evaluation.json").read_bytes())
        self.assertEqual((d["first_test_target"],d["last_test_target"],d["test_count"]),("2007-01","2024-12",216))
    def test_fingerprints_bound(self):
        f=json.loads(F.read_bytes())
        self.assertEqual((f["input_sha256"],f["weights_sha256"]),(k.sha(I.read_bytes()),k.sha(W.read_bytes())))
if __name__=="__main__":unittest.main()
