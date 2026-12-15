import json,subprocess,sys,unittest
from pathlib import Path
import integerloom as loom
H=Path(__file__).parent
P=H/'verified-run'
def read(n):return json.loads((P/(n+'.json')).read_text())
def call(*args):return subprocess.run([sys.executable,'-B',str(H/'integerloom.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_clean_actual_entry(self):
        r=call('predict',P/'weights.json',P/'fixture.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(P/'fixture-result.json').read_bytes())
    def test_wrong_digest_rejected(self):
        r=call('predict',P/'weights.json',P/'fixture.json','--pin','0'*64)
        self.assertEqual(r.returncode,2);self.assertIn(b'weights SHA-256 mismatch',r.stderr);self.assertFalse(r.stdout)
    def test_data_pin_rejected_before_parse(self):
        r=call('train',P/'fixture.json','0'*64,'unused')
        self.assertEqual(r.returncode,2);self.assertIn(b'dataset SHA-256 mismatch',r.stderr)
    def test_wrong_feature_rejected_via_cli(self):
        r=call('predict',P/'weights.json',P/'fixture-result.json')
        self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
    def test_shape(self):
        w=read('weights');w['coefficients'][0].pop()
        with self.assertRaisesRegex(ValueError,'invalid coefficients'):loom.predict(w,read('fixture'))
    def test_overflow(self):
        w=read('weights');w['coefficients'][0][0]=loom.ACC
        with self.assertRaisesRegex(ValueError,'signed 64-bit'):loom.predict(w,read('fixture'))
    def test_decimal_guard(self):
        for x in [True,'0.0000001','NaN','2001',0.1]:
            with self.subTest(x=x),self.assertRaises(ValueError):loom.cell(x)
    def test_heldout_accounting(self):
        e=read('evaluation'); self.assertEqual(e['train_rows']+e['holdout_rows'],178)
        self.assertEqual(sum(sum(row.values()) for row in e['integer_confusion'].values()),e['holdout_rows'])
        self.assertEqual(sum(e['integer_confusion'][y][y] for y in ('1','2','3')), e['correct']['integer'])
        self.assertEqual(e['rational_vs_integer_disagreements'],0)
