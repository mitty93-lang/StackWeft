"""Exact user entrypoint and meter-reconciliation behaviors."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import roomload as r

HERE=Path(__file__).resolve().parent
RUN=HERE/'verified-run'

def cli(*cmd):
    return subprocess.run([sys.executable,'-B',str(HERE/'roomload.py'),*map(str,cmd)],cwd=HERE,text=True,capture_output=True,timeout=20)

class MeterWorkflow(unittest.TestCase):
    def setUp(self):
        self.model=r.read(RUN/'weights.json')

    def fixture(self,body,func):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'meter.csv'
            p.write_text(','.join(r.COLUMNS)+'\n'+body)
            return func(p)

    def test_public_entrypoint_replay(self):
        q=cli('audit',RUN/'example.csv')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads(q.stdout),r.read(RUN/'example-result.json'))

    def test_measured_and_estimate_separate(self):
        ans=r.audit(RUN/'example.csv',self.model)
        self.assertEqual(ans['counts'],{'measured':4,'estimate_review':4,'omitted_hours':0})
        self.assertEqual(ans['weights_sha256'],r.file_hash(RUN/'weights.json'))
        for row in ans['rows']: self.assertNotEqual(row['thermal_measured_wh'] is None,row['thermal_estimated_wh'] is None)

    def test_closed_budget_keeps_residue_visible(self):
        d=r.stamp('2010-01-01T12:00')
        for m in r.MODES:
            self.assertEqual(r.estimate(self.model,d,0,m),0)
            self.assertLessEqual(r.estimate(self.model,d,333,m),333)

    def test_impossible_total_is_rejected_without_replacing_measurement(self):
        b='2010-01-01T00:00,200,100,45,90\n2010-01-01T01:00,70,90,0,\n'
        out=self.fixture(b,lambda p:r.audit(p,self.model))
        self.assertEqual(out['counts'],{'inconsistent_meter_balance':2,'omitted_hours':0})
        self.assertEqual(out['rows'][0]['thermal_measured_wh'],90)
        self.assertEqual(out['energy_wh'],{})

    def test_unavailable_required_meter_blocks_estimate(self):
        out=self.fixture('2010-01-01T00:00,,13,0,\n',lambda p:r.audit(p,self.model))
        self.assertEqual(out['rows'][0]['status'],'insufficient_inputs')
        self.assertIsNone(out['rows'][0]['thermal_estimated_wh'])

    def test_outside_training_range_abstains(self):
        out=self.fixture('2010-01-01T00:00,99999,0,0,\n',lambda p:r.audit(p,self.model))
        self.assertEqual(out['rows'][0]['status'],'outside_training_residual')
        self.assertIsNone(out['rows'][0]['thermal_estimated_wh'])

    def test_omitted_hours_are_counted_not_created(self):
        b='2010-01-01T00:00,200,100,45,10\n2010-01-01T03:00,150,10,0,28\n'
        out=self.fixture(b,lambda p:r.audit(p,self.model))
        self.assertEqual(out['counts'],{'omitted_hours':2,'measured':2})
        self.assertEqual(len(out['rows']),2)

    def test_duplicate_timestamp_and_malformed_numeric(self):
        b='2010-01-01T00:00,200,100,45,10\n2010-01-01T00:00,150,10,0,28\n'
        with self.assertRaisesRegex(ValueError,'chronological'): self.fixture(b,lambda p:r.audit(p,self.model))
        with self.assertRaisesRegex(ValueError,'integer watt-hours'):
            self.fixture('2010-01-01T00:00,NaN,10,0,1\n',lambda p:r.audit(p,self.model))

    def test_export_never_overwrites(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'audit.json'
            a=cli('audit',RUN/'example.csv','--export',out)
            self.assertEqual(a.returncode,0,a.stderr)
            expected=out.read_bytes()
            b=cli('audit',RUN/'example.csv','--export',out)
            self.assertEqual(b.returncode,2)
            self.assertEqual(out.read_bytes(),expected)

    def test_wrong_source_fails_without_training_output(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'bad.zip';out=Path(d)/'out';inp.write_bytes(b'bad bytes')
            a=cli('train',inp,out)
            self.assertEqual(a.returncode,2);self.assertIn('source SHA mismatch',a.stderr);self.assertFalse(out.exists())

    def test_real_frozen_evidence_and_dev_selection(self):
        ev=r.read(RUN/'evaluation.json')
        self.assertEqual(ev['source']['minute_records'],2075259)
        self.assertEqual(self.model['selected'],ev['selected_on_dev'])
        self.assertEqual(ev['eligible_holdout_hours'],7608)
        for baseline in ('residual','clock','all_residual'):
            self.assertLess(ev['test'][self.model['selected']]['mae_wh'],ev['test'][baseline]['mae_wh'])

if __name__=='__main__': unittest.main()
