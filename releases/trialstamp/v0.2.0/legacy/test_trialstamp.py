import copy,subprocess,sys,tempfile,unittest
from pathlib import Path
import trialstamp as t
import benchmark as b
P=Path(__file__).resolve().parent
R=P/'verified-run'
A=t.read(R/'median-receipt.json'); B=t.read(R/'ridge-receipt.json')
def cli(script,*args):
    return subprocess.run([sys.executable,'-B',str(P/script),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_compare_cli(self):
        q=cli('trialstamp.py','compare',R/'median-receipt.json',R/'ridge-receipt.json')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(q.stdout,(R/'comparison.json').read_bytes())
    def test_verify_correct_weights(self):
        self.assertEqual(cli('trialstamp.py','verify',R/'ridge-receipt.json',R/'weights.json').returncode,0)
    def test_mismatch_weight_rejected(self):
        q=cli('trialstamp.py','verify',R/'ridge-receipt.json',R/'baseline-weights.json')
        self.assertEqual(q.returncode,2)
        self.assertIn(b'weights hash',q.stderr)
    def test_two_cohorts_rejected(self):
        x={**B['measurement'],'cohort_sha256':'b'*64}
        with self.assertRaisesRegex(ValueError,'cohort'):t.compare(A,t.make(b'new',x))
    def test_two_metrics_rejected(self):
        x={**B['measurement'],'unit':'hectares'}
        with self.assertRaisesRegex(ValueError,'metric'):t.compare(A,t.make(b'new',x))
    def test_changed_receipt_rejected(self):
        x=copy.deepcopy(B);x['measurement']['value']+=1
        with self.assertRaisesRegex(ValueError,'hash'):t.verify(x)
    def test_record_exact_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as q:
            p=Path(q)/'r.json'
            self.assertEqual(cli('trialstamp.py','record',R/'weights.json',R/'ridge-measurement.json',p).returncode,0)
            self.assertEqual(p.read_bytes(),(R/'ridge-receipt.json').read_bytes())
            self.assertEqual(cli('trialstamp.py','record',R/'weights.json',R/'ridge-measurement.json',p).returncode,2)
    def test_baseline_wins_raw_metric(self):
        x=t.read(R/'evaluation.json')
        self.assertLess(x['outcomes']['median']['area_mae_ha'],x['outcomes']['ridge']['area_mae_ha'])
        self.assertEqual(x['rows']['test'],134)
    def test_model_inference_real_example(self):
        p=cli('benchmark.py','predict',R/'weights.json',R/'example.json')
        self.assertEqual(p.stdout,(R/'example-result.json').read_bytes())
    def test_source_pin(self):
        with self.assertRaisesRegex(ValueError,'checksum'):b.guarded(R/'weights.json')
