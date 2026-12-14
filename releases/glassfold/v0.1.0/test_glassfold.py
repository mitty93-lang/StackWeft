import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import glassfold as g
HERE=Path(__file__).resolve().parent
R=HERE/'verified-run'

def cmd(*a):
    return subprocess.run([sys.executable,'-B',str(HERE/'glassfold.py'),*map(str,a)],capture_output=True,text=True)

class Tests(unittest.TestCase):
    def test_predict_cli(self):
        q=cmd('predict',R/'example.json')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads(q.stdout),g.read(R/'example-result.json'))

    def test_real_evaluate_cli(self):
        r=cmd('evaluate',R/'scorecard.json')
        self.assertEqual(r.returncode,0,r.stderr)
        got=json.loads(r.stdout)
        frozen=g.read(R/'evaluation.json')
        self.assertEqual(got,{key:frozen[key] for key in got})
        self.assertEqual((got['top1_correct'],got['test_set_included'],got['mean_set_size']),(23,30,1.75))

    def test_partition_isolation(self):
        s=g.read(R/'scorecard.json')
        c={r['id'] for r in s['calibration']}
        test={r['id'] for r in s['test']}
        self.assertEqual((len(c),len(test),len(c&test)),(32,32,0))

    def test_duplicate_across_calibration_test(self):
        s=g.read(R/'scorecard.json')
        s['test'][0]['id']=s['calibration'][0]['id']
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'scores.json'
            f.write_bytes(g.stable(s))
            r=cmd('evaluate',f)
            self.assertEqual(r.returncode,2)
            self.assertIn('repeated',r.stderr)

    def test_width_one_when_impossible_rank(self):
        self.assertEqual(g.quantile([0.3,0.4],0.99),1)
        self.assertEqual(g.quantile([0.1,0.2,0.3,0.4],0.60),0.3)

    def test_nonconformity_tie_included(self):
        self.assertEqual(g.predict_set(['b','a'],{'a':0.5,'b':0.5},0.5),['a','b'])

    def test_invalid_normalization(self):
        s=g.read(R/'scorecard.json')
        s['test'][0]['scores']['1']=0.99
        with self.assertRaisesRegex(ValueError,'sum to one'):
            g.harness(s)

    def test_nonfinite_and_bool_rejected(self):
        for x in (False,float('nan'),float('inf'),10**999):
            with self.assertRaises(ValueError): g.prob(x)

    def test_model_shape_rejected(self):
        w=g.read(R/'weights.json')
        w['scale'][0]=0
        with self.assertRaisesRegex(ValueError,'scaler'):
            g.validate(w)

    def test_sources_fail_closed(self):
        r=cmd('train',R/'weights.json',R)
        self.assertEqual(r.returncode,2)
        self.assertIn('checksum',r.stderr)

    def test_baseline_and_disjoint_counts(self):
        e=g.read(R/'evaluation.json')
        self.assertEqual(e['fit_rows']+e['dev_rows']+e['calibration_size']+e['test_size'],213)
        self.assertEqual(e['centroid_correct'],13)
        self.assertEqual(e['majority_correct'],12)
        self.assertEqual(sum(sum(row.values()) for row in e['confusion'].values()),32)
