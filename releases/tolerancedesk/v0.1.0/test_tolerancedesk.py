import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import tolerancedesk as t
H=Path(__file__).parent;D=H/'data';P=H/'verified-run'
def run(*args):return subprocess.run([sys.executable,'-B',str(H/'tolerancedesk.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_exact_positive_reference(self):
        q=run('compare',D/'reference.json',D/'candidate-fp64.json')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(D/'pass-report.json').read_bytes());self.assertEqual(json.loads(q.stdout)['checked'],10)
    def test_exact_negative_reference(self):
        q=run('compare',D/'reference.json',D/'candidate-regression.json')
        self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(q.stdout,(D/'failure-report.json').read_bytes())
        self.assertEqual(json.loads(q.stdout)['issues'],[{'id':'hahn-4','failure':'outside_tolerance'}])
    def test_independent_horner_actual_entrypoint(self):
        q=subprocess.run([sys.executable,'-B',str(H/'rational_example.py'),str(D/'rational-input.json')],capture_output=True)
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(D/'candidate-fp64.json').read_bytes())
    def test_missing_and_unexpected_observations(self):
        a=json.loads((D/'candidate-fp64.json').read_bytes());del a['observations']['hahn-4'];a['observations']['other']='2'
        q=t.compare(json.loads((D/'reference.json').read_bytes()),a);self.assertFalse(q['passed'])
        self.assertCountEqual(q['issues'],[{'id':'hahn-4','failure':'missing'},{'id':'other','failure':'unexpected'}])
    def test_pin_and_duplicate_json_rejected(self):
        q=run('compare',D/'reference.json',D/'candidate-fp64.json','--reference-pin','0'*64)
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
        with self.assertRaisesRegex(ValueError,'duplicate JSON'):t.decode(b'{"d":"1","d":"2"}')
    def test_exact_model_prediction(self):
        q=run('predict',P/'weights.json',P/'fixture.json')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
    def test_outside_model_range_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.json';p.write_text('{"temperatures":{"x":"99999"}}')
            q=run('predict',P/'weights.json',p);self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_bad_numbers_not_coerced(self):
        for x in [1.2,True,'NaN','Infinity','1e123','1:2']:
            with self.subTest(x=x),self.assertRaises(ValueError):t.num(x)
    def test_mixed_tolerance_boundary(self):
        q={'schema':t.SCHEMA,'provenance':'mathematical unit reference','checks':{'p':{'expected':'100','absolute':'0.1','relative':'0.002'}}}
        self.assertTrue(t.compare(q,{'observations':{'p':'100.2'}})['passed'])
        self.assertFalse(t.compare(q,{'observations':{'p':'100.20001'}})['passed'])
    def test_benchmark_locked(self):
        e=json.loads((P/'evaluation.json').read_bytes())
        self.assertEqual((e['fit_rows'],e['development_rows'],e['heldout_rows']),(158,43,35))
        self.assertEqual(e['chosen_degree'],8);self.assertLess(t.num(e['heldout_mae']),t.num(e['quadratic_baseline_mae']))
