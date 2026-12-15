import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import sparseloom as loom
H=Path(__file__).parent;V=H/'verified-run'
def cli(*args):return subprocess.run([sys.executable,'-B',str(H/'sparseloom.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_actual_prediction_exact(self):
        r=cli('predict',V/'weights.json',V/'fixture.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(V/'fixture-result.json').read_bytes())
    def test_actual_custom_fits_all_architectures(self):
        with tempfile.TemporaryDirectory() as d:
            for k in loom.METHODS:
                p=Path(d)/(k+'.json')
                q=cli('fit',H/'data/fit-example.json',p,'--method',k)
                self.assertEqual(q.returncode,0,q.stderr)
                r=cli('predict',p,V/'fixture.json')
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertEqual(len(json.loads(r.stdout)['predictions']),4)
                self.assertEqual(loom.Classifier(json.loads(p.read_bytes())).method,k)
    def test_refuse_existing_weight_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'keep.json';p.write_bytes(b'prior data')
            q=cli('fit',H/'data/fit-example.json',p)
            self.assertEqual(q.returncode,2);self.assertEqual(p.read_bytes(),b'prior data')
    def test_wrong_input_through_entrypoint(self):
        q=cli('predict',V/'weights.json',V/'fixture-result.json')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_wrong_weight_pin_through_entrypoint(self):
        q=cli('predict',V/'weights.json',V/'fixture.json','--pin','0'*64)
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_bad_pairs(self):
        for x in ([[3,1],[3,2]],[[3,2],[2,5]],[[5,0]],[[856,1]],[[True,4]],[[1,1.5]]):
            with self.subTest(x=x),self.assertRaises(ValueError):loom.sparse(x,856)
    def test_data_only_model_validate_counts(self):
        w=json.loads((V/'weights.json').read_bytes());w['feature_totals']['1'][0][1]=10**20
        with self.assertRaisesRegex(ValueError,'out-of-range'):loom.Classifier(w)
    def test_bad_source_pin_preserves_destination(self):
        q=cli('benchmark',V/'fixture.json','never-created')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout);self.assertIn(b'SHA-256 mismatch',q.stderr)
    def test_group_by_support_even_when_counts_differ(self):
        a,b,c,removed=loom.split([('1',[[2,1]]),('1',[[2,7]]),('3',[[4,2]]),('4',[[4,9]])])
        self.assertEqual(removed,2);self.assertEqual(sorted(map(len,(a,b,c))),[0,0,2])
    def test_holdout_evidence(self):
        e=json.loads((V/'evaluation.json').read_bytes())
        self.assertEqual((e['train_records'],e['development_records'],e['heldout_records']),(651,192,237))
        self.assertEqual(e['heldout_correct'],225);self.assertEqual(e['heldout_majority_correct'],23)
        self.assertEqual(e['selected'],max(e['development_correct'],key=e['development_correct'].get))
