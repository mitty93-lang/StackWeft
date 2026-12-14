import io,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import meterintake as m, forecast as f
P=Path(__file__).resolve().parent
R=P/'verified-run'
def cli(script,*args):
    return subprocess.run([sys.executable,'-B',str(P/script),*map(str,args)],capture_output=True,text=True)
class Tests(unittest.TestCase):
    def test_real_ingestion_cli(self):
        a=cli('meterintake.py',R/'meter-excerpt.csv','--archive-endday-midnight')
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertIn('2018-01-02T00:00:00',a.stdout)
    def test_strict_backward_reject(self):
        a=cli('meterintake.py',R/'meter-excerpt.csv')
        self.assertEqual(a.returncode,2)
    def test_missing_header(self):
        with self.assertRaises(ValueError):list(m.ingest(io.StringIO('date\n')))
    def test_nonfinite(self):
        with self.assertRaises(ValueError):list(m.ingest(io.StringIO('date,Usage_kWh\n01/01/2018 00:15,nan\n')))
    def test_gap_flag(self):
        rows=list(m.ingest(io.StringIO('date,Usage_kWh\n01/01/2018 00:15,1\n01/01/2018 00:45,2\n')))
        self.assertEqual([x[2] for x in rows],[False,True])
    def test_ridge_exact_cli(self):
        a=cli('forecast.py','predict',R/'example.json','--method','ridge')
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(a.stdout.encode(),(R/'example-result.json').read_bytes())
    def test_persistence_default(self):
        a=cli('forecast.py','predict',R/'example.json')
        self.assertEqual(a.returncode,0,a.stderr)
        self.assertEqual(json.loads(a.stdout)['estimated_kwh'],json.loads((R/'example.json').read_bytes())['lag_kwh'][0])
    def test_bad_feature_values(self):
        x=json.loads((R/'example.json').read_bytes())
        x['lag_kwh'][1]=False
        with self.assertRaises(ValueError):f.features(x)
    def test_pin_rejected(self):
        with self.assertRaisesRegex(ValueError,'SHA'):f.prepare(R/'weights.json')
    def test_frozen_leakage_bound_and_baselines(self):
        e=json.loads((R/'evaluation.json').read_bytes())
        a,b,c=e['split_bounds']
        self.assertTrue(a['last']<b['first']<b['last']<c['first'])
        self.assertEqual(c['rows'],5857)
        self.assertLess(e['mae_kwh']['last_interval'],e['mae_kwh']['ridge'])
