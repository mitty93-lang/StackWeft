import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import patchquant as p

HERE=Path(__file__).resolve().parent
FIX=HERE/'verified-run'
W=p.validate(p.load_json(FIX/'weights.json'))
X=p.load_json(FIX/'example.json')
E=p.load_json(FIX/'evaluation.json')
EXPECT=p.load_json(FIX/'example-result.json')

def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'patchquant.py'),*map(str,args)],capture_output=True,text=True)

class PatchTests(unittest.TestCase):
    def test_real_prediction(self):
        r=cli('predict',FIX/'example.json')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout),EXPECT)

    def test_compile_roundtrip(self):
        for b in (4,6,8):
            r=cli('compile','--bits',b)
            q=json.loads(r.stdout)
            self.assertEqual(q,p.compile_model(W,b))
            with tempfile.TemporaryDirectory() as t:
                f=Path(t)/'compiled.json'
                f.write_text(r.stdout)
                got=cli('run-int',f,FIX/'example.json')
                self.assertEqual(got.returncode,0,got.stderr)
                self.assertEqual(json.loads(got.stdout)['integer_label'],p.predict(W,X,b)['integer_label'])

    def test_frozen_int8(self):
        self.assertEqual(cli('compile').stdout.encode(),(FIX/'int8.json').read_bytes())

    def test_audit_exact_path(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'cases.json'
            f.write_bytes(p.encode([{'features':X,'label':'GRASS'},{'features':X}]))
            r=cli('audit',f)
            self.assertEqual(r.returncode,0,r.stderr)
            rows=json.loads(r.stdout)['cases']
            self.assertEqual(rows[0]['reference'],'GRASS')
            self.assertNotIn('reference',rows[1])
            self.assertEqual(rows[0]['integer_label'],rows[1]['integer_label'])

    def test_integer_bound(self):
        for bits in (4,6,8):
            q=p.compile_model(W,bits)
            m=q['qmax']
            self.assertEqual(p.distance([-m]*16,[m]*16),q['max_squared_integer_distance'])
            self.assertLess(q['max_squared_integer_distance'],2**31)

    def test_feature_key_and_number(self):
        for y in ({},dict(X, extra=1),dict(X, **{p.FIELDS[0]:False}),dict(X, **{p.FIELDS[0]:float('nan')})):
            with self.assertRaises(ValueError):
                p.predict(W,y)

    def test_malformed_compiled(self):
        q=p.compile_model(W,8)
        q['prototype_ints']['SKY'][0][0]=128
        with self.assertRaisesRegex(ValueError,'integer prototype value'):
            p.run_integer(q,X)

    def test_invalid_weights(self):
        q=copy.deepcopy(W)
        q['scales'][0]=0
        with self.assertRaisesRegex(ValueError,'invalid positive scale'):
            p.compile_model(q,8)

    def test_holdout_receipt(self):
        self.assertEqual(E['test_rows']+E['test_training_overlaps_removed'],2100)
        self.assertEqual(E['float_correct'],1334)
        self.assertEqual(E['one_centroid_correct'],1309)
        self.assertEqual(E['tested_bit_widths']['8']['agree_with_float'],1843)
        self.assertEqual(sum(sum(row.values()) for row in E['tested_bit_widths']['8']['confusion'].values()),1851)

    def test_reject_wrong_upstream(self):
        r=cli('train',FIX/'weights.json',FIX)
        self.assertEqual(r.returncode,2)
        self.assertIn('checksum',r.stderr)

if __name__=='__main__':
    unittest.main()
