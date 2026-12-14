import itertools
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import fleetwindow as f

HERE=Path(__file__).resolve().parent
RUN=HERE/'verified-run'

def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'fleetwindow.py'),*map(str,args)],
                          cwd=HERE,capture_output=True,text=True,timeout=30)

class Workflow(unittest.TestCase):
    def setUp(self):
        self.model=f.read(RUN/'weights.json')
        self.doc=f.read(RUN/'example.json')
        self.cfg=self.doc['policy']

    def test_actual_cli_public_plan(self):
        res=cli('plan','verified-run/example.json')
        self.assertEqual(res.returncode,0,res.stderr)
        self.assertEqual(json.loads(res.stdout),f.read(RUN/'example-result.json'))

    def test_compare_and_calendar_replay(self):
        res=cli('compare','verified-run/example.json')
        self.assertEqual(res.returncode,0,res.stderr)
        options=json.loads(res.stdout)
        self.assertEqual(options['weather'],f.read(RUN/'example-result.json'))
        self.assertEqual(options['calendar'],f.read(RUN/'example-calendar.json'))
        self.assertNotEqual(options['weather']['forecast'],options['calendar']['forecast'])

    def test_exact_small_solver_matches_independent_exhaustion(self):
        cfg=dict(self.cfg,per_unit=10,max_units_per_hour=3,budget_unit_hours=5,gap_cost=3,unit_hour_cost=2,switch_cost=5)
        def simulate(x):
            return (sum(3*max(0,y-10*j)+2*j for y,j in zip([29,19,0,34],x))+
                    5*(x[0]+x[-1]+sum(abs(a-b) for a,b in zip(x,x[1:]))),x)
        rows=(simulate(p) for p in itertools.product(range(4),repeat=4) if p[2]==0 and sum(p)<=5)
        opt=min(rows)
        plan=f.optimize([29,19,0,34],[True,True,False,True],cfg)
        self.assertEqual((plan['objective'],tuple(plan['planned_units'])),opt)

    def test_hard_budget(self):
        result=f.plan(self.model,self.doc)
        self.assertEqual(sum(result['planned_units']),result['unit_hours'])
        self.assertLessEqual(result['unit_hours'],self.cfg['budget_unit_hours'])
        self.assertLessEqual(max(result['planned_units']),self.cfg['max_units_per_hour'])

    def test_zero_budget(self):
        result=f.optimize([500],[True],dict(self.cfg,budget_unit_hours=0))
        self.assertEqual(result['planned_units'],[0]);self.assertEqual(result['uncovered_proxy'],500)

    def test_closed_forces_zero(self):
        self.doc['hours'][9]['open']=False
        result=f.plan(self.model,self.doc)
        for key in ('forecast','planning_load','planned_units'): self.assertEqual(result[key][9],0)

    def test_bad_hour_and_bad_policy_rejected(self):
        self.doc['hours'][2]['hour']=3
        with self.assertRaises(ValueError): f.plan(self.model,self.doc)
        with self.assertRaises(ValueError): f.optimize([1],[True],dict(self.cfg,per_unit=True))

    def test_nonfinite_weather_rejected(self):
        self.doc['hours'][0]['humidity_pct']=float('nan')
        with self.assertRaises(ValueError): f.plan(self.model,self.doc)

    def test_no_overwrite_and_duplicate_keys_cli(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'out.json'
            res=cli('plan','verified-run/example.json','--export',out)
            self.assertEqual(res.returncode,0,res.stderr)
            preserved=out.read_bytes()
            self.assertNotEqual(cli('plan','verified-run/example.json','--export',out).returncode,0)
            self.assertEqual(out.read_bytes(),preserved)
            out.write_text('{"date":"2018-09-01","date":"2018-09-02"}')
            self.assertIn('duplicate JSON field',cli('plan',out).stderr)

    def test_provenance_and_evaluation_contract(self):
        record=f.read(RUN/'evaluation.json')
        self.assertEqual(self.model['attribution'],f.AUTHOR)
        self.assertEqual(record['source_sha256'],f.SOURCE)
        self.assertEqual(record['fit_hours']+record['dev_hours']+record['test_hours'],8760)
        self.assertLess(record['held_out']['weather']['open_mae'],record['held_out']['calendar']['open_mae'])
        self.assertEqual(self.model['planning_percentage'],record['planning_percentage'])

    def test_reject_nonoriginal_training_zip_and_leave_no_output(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'in.zip'; out=Path(d)/'out'
            inp.write_bytes(b'not the training archive')
            res=cli('train',inp,out)
            self.assertEqual(res.returncode,2);self.assertIn('source SHA mismatch',res.stderr)
            self.assertFalse(out.exists())

if __name__=='__main__': unittest.main()
