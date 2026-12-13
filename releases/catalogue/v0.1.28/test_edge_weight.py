"""Independent offline behavior checks on archived measured-source fixtures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import edge_weight as e

ROOT = Path(__file__).resolve().parent
ARGS = ['qualify','drive-affine.json','drive-int8.json','drive-samples.json']

class EdgeWeightTests(unittest.TestCase):
    def run_cli(self, *argv):
        return subprocess.run([sys.executable,str(ROOT/'edge_weight.py'),*argv],
                              cwd=ROOT,text=True,capture_output=True,check=False)

    def test_pack_exact(self):
        p=self.run_cli('pack','drive-affine.json')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,(ROOT/'drive-int8.json').read_text())

    def test_predict(self):
        p=self.run_cli('predict','drive-int8.json','drive-samples.json')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(len(json.loads(p.stdout)[0]),11)

    def test_qualification_exact(self):
        p=self.run_cli(*ARGS,'--max-error','2','--min-agreement','1','--max-ratio','.4')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(p.stdout,(ROOT/'drive-qualification.json').read_text())

    def test_strict_budgets_report_failure(self):
        p=self.run_cli(*ARGS,'--max-error','0','--min-agreement','1','--max-ratio','.01')
        self.assertEqual(p.returncode,2,p.stderr)
        self.assertFalse(json.loads(p.stdout)['passed'])

    def test_invalid_budget(self):
        p=self.run_cli(*ARGS,'--max-error','nan','--min-agreement','1','--max-ratio','.4')
        self.assertEqual(p.returncode,1)

    def test_integrity_tamper(self):
        obj=e.read(ROOT/'drive-int8.json'); obj['scales'][0]*=2
        with self.assertRaisesRegex(ValueError,'SHA-256 mismatch'): e.unwrap(obj)

    def test_pack_reject_ragged(self):
        obj=e.read(ROOT/'drive-affine.json'); obj['weights'][1].pop()
        with self.assertRaisesRegex(ValueError,'wrong vector length'): e.quantize(obj)

    def test_reference_model_mismatch(self):
        obj=e.read(ROOT/'drive-affine.json'); obj['bias'][1]*=2
        with self.assertRaisesRegex(ValueError,'does not refer'):
            e.eval_pair(obj,e.read(ROOT/'drive-int8.json'),e.read(ROOT/'drive-samples.json'),2,1,.4)

    def test_shapes_and_nonfinite(self):
        obj=e.read(ROOT/'drive-int8.json')
        a,s,b,ni=e.unwrap(obj)
        with self.assertRaisesRegex(ValueError,'wrong vector length'): list(e.sample_vectors([[1]],ni,len(b)))
        m=e.read(ROOT/'drive-affine.json'); m['weights'][0][0]=float('inf')
        with self.assertRaisesRegex(ValueError,'finite'): e.quantize(m)

    def test_duplicate_member(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_text('{"schema":"x","schema":"y"}')
            r=self.run_cli('pack',str(p))
            self.assertEqual(r.returncode,1)
            self.assertIn('duplicate JSON member',r.stderr)

if __name__=='__main__':
    unittest.main()
