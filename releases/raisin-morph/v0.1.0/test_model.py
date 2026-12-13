import json
import math
from pathlib import Path
import subprocess
import sys
import unittest

import inference as m

D=Path(__file__).parent/'verified-run'


class Tests(unittest.TestCase):
    def setUp(self):
        self.w=m.validate(m.read(D/'weights.json'))
        self.r=m.read(D/'example.json')

    def test_actual_cli(self):
        p=subprocess.check_output([sys.executable,'inference.py',str(D/'example.json')])
        self.assertEqual(json.loads(p),m.read(D/'example-result.json'))

    def test_manual_logistic(self):
        z=sum((self.r[k]-v)/s*b for k,v,s,b in zip(m.FIELDS,self.w['mean'],self.w['scale'],self.w['coef']))+self.w['intercept']
        self.assertAlmostEqual(m.probability(self.w,self.r),1/(1+math.exp(-z)),places=14)

    def test_bad_fields(self):
        for r in ({},dict(self.r,Class='Besni'),dict(self.r,Extent=True),dict(self.r,Area=float('nan')),dict(self.r,Eccentricity=2)):
            with self.assertRaises(ValueError):m.predict(self.w,r)

    def test_bad_weights(self):
        with self.assertRaises(ValueError):m.validate(dict(self.w,scale=[0]*7))

    def test_evaluation_integrity(self):
        r=m.read(D/'evaluation.json')
        self.assertEqual([r['splits'][k]['rows'] for k in ('train','validation','test')],[576,144,180])
        s=r['test']
        self.assertEqual([s[k]['correct'] for k in ('model','area_only','majority')],[160,147,90])
        self.assertLess(s['portable_max_score_delta'],1e-12)
        self.assertEqual(sum(sum(c) for c in s['model']['confusion']),180)


if __name__=='__main__':
    unittest.main()
