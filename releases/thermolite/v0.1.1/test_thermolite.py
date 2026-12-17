import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import thermolite as t

ROOT=Path(__file__).parent
VR=ROOT/'verified-run'
W=VR/'weights.json'
CSV=VR/'example.csv'
O=VR/'example-outcomes.csv'
R=VR/'example-result.json'

class ThermoTest(unittest.TestCase):
    def run_cli(self,*a):
        return subprocess.run([sys.executable,'-B',str(ROOT/'thermolite.py'),*map(str,a)],capture_output=True)
    def test_cli_forecast(self):
        r=self.run_cli('forecast',CSV); self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(r.stdout,R.read_bytes())
    def test_cli_reconciliation(self):
        r=self.run_cli('reconcile',CSV,R,O); self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,(VR/'example-reconciliation.json').read_bytes())
        self.assertTrue(any(x['signed_estimate_minus_measured_c'] is not None for x in json.loads(r.stdout)['records']))
    def test_receipt_tamper(self):
        with tempfile.TemporaryDirectory() as p:
            f=Path(p)/'receipt.json';d=json.loads(R.read_bytes());d['samples'][0]['status']='fake';f.write_text(t.render(d))
            r=self.run_cli('reconcile',CSV,f,O);self.assertEqual(r.returncode,2);self.assertIn(b'receipt differs',r.stderr)
    def test_outcomes_never_forecast_fields(self):
        with self.assertRaises(ValueError): t.read_csv(O.read_bytes())
    def test_reject_duplicate_time(self):
        b=CSV.read_bytes()
        with self.assertRaisesRegex(ValueError,'duplicate'): t.read_csv(b+b.splitlines(keepends=True)[1])
    def test_missing_lag_abstains(self):
        self.assertEqual(json.loads(R.read_bytes())['samples'][0]['status'],'missing_exact_previous_hour')
    def test_status_outside_support(self):
        d=t.read_csv(CSV.read_bytes());w=json.loads(W.read_bytes());w['fit_support'][0]=[79,80]
        self.assertIn('outside_fit_support',[x['status'] for x in t.forecast(d,w,'x','y')['samples']])
    def test_nonfinite_refused(self):
        b=CSV.read_bytes().splitlines();v=b[1].split(b',');v[1]=b'nan';b[1]=b','.join(v)
        with self.assertRaises(ValueError): t.read_csv(b'\n'.join(b))
    def test_weights_small_and_complete(self):
        w=t.validate(json.loads(W.read_bytes()));self.assertLess(len(W.read_bytes()),1024);self.assertEqual(w['attribution'],t.OWNER)
    def test_valid_holdout_summary(self):
        e=json.loads((VR/'evaluation.json').read_bytes());h=e['test']
        self.assertLess(e['first_development_day'],e['first_test_day']);self.assertGreater(h['rows'],100)
        self.assertLessEqual(h['rows'],h['available'])
        self.assertEqual(e['default']=='model',e['development_model_mae_c']<e['development_persistence_mae_c'])
    def test_input_order_stable_sample(self):
        d=t.read_csv(CSV.read_bytes());rev=dict(reversed(list(d.items())));w=json.loads(W.read_bytes())
        self.assertEqual(t.forecast(d,w,'x','y'),t.forecast(rev,w,'x','y'))

if __name__=='__main__': unittest.main()
