from pathlib import Path
import json,subprocess,sys,unittest
import recipebench as r
P=Path(__file__).resolve().parent; R=P/'verified-run'
class TestRecipe(unittest.TestCase):
    def test_predict_cli(self):
        q=subprocess.run([sys.executable,'-B',str(P/'recipebench.py'),'predict',str(R/'weights.json'),str(R/'example.json')],check=True,capture_output=True)
        self.assertEqual(q.stdout,(R/'example-result.json').read_bytes())
    def test_eval_controls(self):
        e=json.loads((R/'evaluation.json').read_bytes())
        self.assertEqual((e['test_rows'],e['train_rows'],e['held_out_region']),(77,363,1))
        self.assertEqual((e['correct'],e['raw_baseline_correct'],e['majority_correct']),(68,67,59))
    def test_trial_budget(self):
        e=json.loads((R/'evaluation.json').read_bytes())
        self.assertEqual(len(e['trials']),e['budget'])
        self.assertEqual(max(t['validation_correct'] for t in e['trials']),e['selected']['validation_correct'])
    def test_negative_value(self):
        with self.assertRaises(ValueError):r.vector([-1]*6,'log')
    def test_logshare(self):
        self.assertAlmostEqual(sum(__import__('math').exp(x) for x in r.vector([10,0,33,45,12,2],'logshare')),1)
    def test_unknown_transform(self):
        with self.assertRaises(ValueError):r.vector([10]*6,'unsupported')
    def test_repeated_vector_rejected(self):
        raw='Channel,Region,Fresh,Milk,Grocery,Frozen,Detergents_Paper,Delicassen\n1,1,1,2,3,4,5,6\n2,2,1,2,3,4,5,6'
        with self.assertRaisesRegex(ValueError,'duplicate'):r.read_csv(raw)
    def test_absent_class_rejected(self):
        with self.assertRaisesRegex(ValueError,'both labels'):r.read_csv('Channel,Region,Fresh,Milk,Grocery,Frozen,Detergents_Paper,Delicassen\n1,1,1,2,3,4,5,6')
    def test_corrupt_source(self):
        with self.assertRaisesRegex(ValueError,'checksum'):r.load_source(R/'weights.json')
    def test_pinned_export_attribution(self):
        w=json.loads((R/'weights.json').read_bytes())
        self.assertEqual(w['creator'],r.CREDIT)
