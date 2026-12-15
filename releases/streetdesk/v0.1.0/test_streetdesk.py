import datetime as dt,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import streetdesk as s
H=Path(__file__).parent;P=H/'verified-run'
def run(*args):return subprocess.run([sys.executable,'-B',str(H/'streetdesk.py'),*map(str,args)],capture_output=True)
def weights():return json.loads((P/'weights.json').read_bytes())
class Tests(unittest.TestCase):
    def test_actual_user_plan_replay(self):
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','160')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
    def test_capacity_rejects_underfunded_but_accepts_covered(self):
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','0','--gate')
        self.assertEqual(q.returncode,1,q.stderr);self.assertGreater(json.loads(q.stdout)['projected_uncovered_intake'],0)
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','400','--gate')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(json.loads(q.stdout)['projected_uncovered_intake'],0)
    def test_wrong_pin_fails_closed(self):
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','160','--pin','0'*64)
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_malformed_date_gap_duplicate(self):
        b=(P/'fixture.csv').read_bytes().splitlines()
        for lines in [[b[0],b[1],*b[3:]],[b[0],b[1],b[1],*b[2:]],[b[0],b'2019-2-1,94',*b[2:]]]:
            with self.assertRaises(ValueError):s.rows(b'\n'.join(lines)+b'\n')
    def test_weights_contract(self):
        w=weights();w['monthly']=[1]*11
        with self.assertRaises(ValueError):s.validate(w)
    def test_fitted_vs_baseline_output_is_distinct(self):
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','160','--method','weekday-median')
        self.assertEqual(q.returncode,0,q.stderr);a=json.loads(q.stdout)
        self.assertTrue(all(x['development_reserve']==0 for x in a['days']))
        self.assertEqual(a['method'],'weekday-median')
    def test_frozen_chronology_and_metrics(self):
        e=json.loads((P/'evaluation.json').read_bytes())
        self.assertEqual((e['fit_days'],e['heldout_start'],e['heldout_end']),(1461,'2019-01-07','2019-12-29'))
        self.assertEqual(e['selected'],min(e['development'],key=lambda k:e['development'][k]['mae']))
        self.assertLess(e['heldout'][e['selected']]['mae'],e['heldout']['weekday-median']['mae'])
        self.assertEqual(e['heldout_within_planning_reserve'],331)
    def test_full_authentic_retrain(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/'replay'
            q=run('train',H/'data/street-condition-2014-2019.csv',out)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual({p.name:p.read_bytes() for p in out.iterdir()},{p.name:p.read_bytes() for p in P.iterdir()})
    def test_model_refuses_more_than_seven_days(self):
        q=run('plan',P/'fixture.csv',P/'weights.json','--capacity','160','--horizon','8')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
