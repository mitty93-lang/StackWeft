import copy,json,subprocess,sys,unittest
from pathlib import Path
import vowelfacet as v
H=Path(__file__).parent;P=H/'verified-run'
def read(n):return json.loads((P/(n+'.json')).read_text())
def run(*args):return subprocess.run([sys.executable,'-B',str(H/'vowelfacet.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_positive_exact_main(self):
        r=run('predict',P/'weights.json',P/'fixture.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(P/'fixture-result.json').read_bytes())
    def test_negative_exact_main(self):
        r=run('predict',P/'weights.json',P/'fixture-result.json')
        self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
    def test_reject_source_digest(self):
        q=run('train',P/'fixture.json','never-created')
        self.assertEqual(q.returncode,2);self.assertIn(b'SHA-256 mismatch',q.stderr)
    def test_reject_nonfinite_and_types(self):
        for z in (True,'1',float('nan'),float('inf'),1e20):
            with self.assertRaises(ValueError):v.vector([z]*10)
    def test_reject_wrong_model(self):
        w=read('weights');w['prototypes'][0].clear()
        with self.assertRaises(ValueError):v.predict(w,read('fixture'))
    def test_frozen_split_and_results(self):
        e=read('evaluation')
        self.assertEqual((e['train_rows'],e['test_rows'],e['training_speakers'],e['holdout_speakers']),(528,462,8,7))
        self.assertEqual(e['chosen'],max(e['grouped_cv_correct'],key=e['grouped_cv_correct'].get))
        self.assertEqual((e['test_correct'],e['centroid_baseline_correct'],e['fixed_class_baseline_correct']),(239,168,42))
    def test_weights_contain_no_group_key(self):
        w=v.validate(read('weights'));self.assertEqual(len(w['prototypes']),11)
        self.assertTrue(all(len(item)==8 for item in w['prototypes']))
        self.assertNotIn('speaker_id',w)
