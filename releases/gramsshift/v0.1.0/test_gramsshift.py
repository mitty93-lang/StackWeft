import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import gramsshift as g
H=Path(__file__).parent;D=H/'data';P=H/'verified-run'
S=D/'neso-snapshot.json.gz';W=P/'weights.json';F=P/'fixture.json'
def run(*args):return subprocess.run([sys.executable,'-B',str(H/'gramsshift.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_default_actual_plan(self):
        q=run('plan',S,W,F)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
        self.assertEqual(json.loads(q.stdout)['choice']['forecast_savings_g'],157.5)
    def test_explicit_fitted_actual_plan(self):
        q=run('plan',S,W,F,'--method','fitted')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fitted-fixture-result.json').read_bytes())
    def test_gate_infeasible_real_data(self):
        q=run('plan',S,W,D/'infeasible.json')
        self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(json.loads(q.stdout)['status'],'budget_shortfall');self.assertIsNone(json.loads(q.stdout)['choice'])
    def test_bound_shorter_than_duration(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'bad.json';d=json.loads(F.read_bytes());d['last_slot']=17;f.write_text(json.dumps(d))
            q=run('plan',S,W,f)
            self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(json.loads(q.stdout)['status'],'no_window')
    def test_mass_conversion_and_exhaustive_optimum(self):
        r=g.load(S);w=json.loads(W.read_bytes());f=json.loads(F.read_bytes())
        x=g.plan(r,w,f,'same-time-yesterday');start,_,a,_=g.snapshot(r)
        i=(g.civil(f['day'])-start).days
        work=f['duration_slots']; y=a[i-1]
        sums=[sum(y[j:j+work])*f['power_w']/2000 for j in range(f['first_slot'],f['last_slot']-work+2)]
        self.assertEqual(min(sums),x['choice']['forecast_grams'])
        self.assertEqual(x['energy_wh'],work*f['power_w']/2)
    def test_wrong_weight_digest_stops(self):
        q=run('plan',S,W,F,'--pin','0'*64)
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout);self.assertIn(b'SHA-256 mismatch',q.stderr)
    def test_corrupted_model_profile_rejected(self):
        a=json.loads(W.read_bytes());a['profile'][0].pop()
        with self.assertRaises(ValueError):g.validated(a)
    def test_full_exact_retrain(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'run';q=run('train',S,p)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual({f.name:f.read_bytes() for f in p.iterdir()},{f.name:f.read_bytes() for f in P.iterdir()})
    def test_chronology_and_baseline_honesty(self):
        q=json.loads((P/'evaluation.json').read_bytes());self.assertEqual((q['fit_days'],q['development_days'],q['heldout_days']),(61,31,59))
        self.assertEqual(q['holdout'][q['method']]['slots'],2832)
        self.assertGreater(q['holdout'][q['method']]['mae_g_per_kwh'],q['holdout']['same-time-yesterday']['mae_g_per_kwh'])
