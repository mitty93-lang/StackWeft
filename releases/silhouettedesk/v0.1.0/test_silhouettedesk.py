import copy,hashlib,json,subprocess,sys,unittest
from pathlib import Path
import silhouettedesk as s
P=Path(__file__).resolve().parent
R=P/'verified-run'
W=s.validate(s.read(R/'weights.json'))
X=s.read(R/'example.json')
E=s.read(R/'evaluation.json')
class Tests(unittest.TestCase):
    def test_real_cli(self):
        x=subprocess.run([sys.executable,'-B',str(P/'silhouettedesk.py'),'audit',str(R/'example.json')],check=True,capture_output=True)
        self.assertEqual(x.stdout,(R/'example-result.json').read_bytes())
    def test_valid_geometry(self):
        self.assertTrue(all(i>0 for i in W['iqr']))
        self.assertEqual(len(W['samples']),658)
    def test_reference_not_an_input(self):
        z=copy.deepcopy(X[0]); a=s.batch(W,[z])['rows'][0]['candidate']
        z['reference']='opel' if z['reference']!='opel' else 'bus'
        self.assertEqual(a,s.batch(W,[z])['rows'][0]['candidate'])
    def test_repeat_ids(self):
        with self.assertRaises(ValueError):s.batch(W,[X[0],X[0]])
    def test_bad_features(self):
        for x in ([],[True]*18,[4001]*18):
            with self.assertRaises(ValueError):s.predict(W,x)
    def test_out_of_range_reported(self):
        z=copy.deepcopy(X[0]['features']);z[0]=4000
        self.assertIn(1,s.predict(W,z)['outside_features'])
    def test_weights_shape(self):
        w=copy.deepcopy(W);w['iqr'][0]=0
        with self.assertRaises(ValueError):s.validate(w)
    def test_receipt_counts(self):
        self.assertEqual(sum(E['archive_counts']),846)
        self.assertEqual(E['test_rows'],188)
        self.assertEqual(sum(sum(v.values()) for v in E['confusion'].values()),188)
    def test_selected_vs_centroid(self):
        self.assertGreater(E['held_out_correct'],E['centroid_correct'])
    def test_upstream_checks_before_parse(self):
        with self.assertRaisesRegex(ValueError,'checksum'):s.load_archive(R/'weights.json')
