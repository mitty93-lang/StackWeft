import json,pathlib,subprocess,sys,unittest
import coolerbench as c
R=pathlib.Path(__file__).parent;V=R/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w=c.validate(json.loads((V/'weights.json').read_bytes()))
        cls.text=(V/'example.csv').read_text()
    def cli(self,*a):
        return subprocess.run([sys.executable,str(R/'coolerbench.py'),*map(str,a)],capture_output=True,text=True,timeout=15)
    def test_actual_audit_cli(self):
        p=self.cli('audit',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(q) for q in p.stdout.splitlines()],json.loads((V/'example-audit.json').read_bytes()))
    def test_actual_review_cli(self):
        p=self.cli('review',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(q) for q in p.stdout.splitlines()],json.loads((V/'example-result.json').read_bytes()))
    def test_review_uses_the_simpler_measured_tie_default(self):
        q=c.review(self.w,c.parse(self.text))
        self.assertTrue(all(x['default_method']=='mean_ts2_nearest_centroid' for x in q))
        self.assertTrue(all(x['default_condition'] in c.CLASSES for x in q))
    def test_missing_physical_samples_stay_uninferred(self):
        p=self.cli('review',V/'short-example.csv');self.assertEqual(p.returncode,0,p.stderr)
        q=[json.loads(x) for x in p.stdout.splitlines()]
        self.assertTrue(q)
        self.assertTrue(all(x['review_reasons']==['incomplete_cycle'] and x['default_condition'] is None and x['experimental_accepted_condition'] is None for x in q))
        self.assertTrue(all(x['missing_samples']==[59] for x in q))
    def test_bad_csv_fails_closed(self):
        p=self.cli('review',V/'weights.json');self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
    def test_duplicate_samples_cannot_replace_missing_data(self):
        line=self.text.strip().splitlines()[-1]
        with self.assertRaises(ValueError):c.parse(self.text+line+'\n')
    def test_invalid_temperatures_rejected(self):
        h,a,*_=self.text.splitlines();q=a.split(',');q[-1]='NaN'
        with self.assertRaises(ValueError):c.parse(h+'\n'+','.join(q)+'\n')
    def test_model_schema_rejects_bad_covariance(self):
        bad=dict(self.w,params=[])
        with self.assertRaises(ValueError):c.validate(bad)
    def test_outside_support_is_review_only(self):
        z=c.materialize(next(iter(c.parse(self.text).values())))
        vec=c.feature(z);vec[0]=300.0
        q=c.classify(self.w,vec)
        self.assertIsNone(q['accepted_condition']);self.assertIn('outside_training_support',q['review_reasons'])
    def test_exact_evaluation_record_counts(self):
        e=json.loads((V/'evaluation.json').read_bytes());t=e['heldout']
        self.assertEqual(e['splits']['test']['rows'],t['rows'])
        self.assertEqual(t['model_correct'],sum(x[i] for i,x in enumerate(t['model_confusion'])))
        self.assertEqual(t['baseline_correct'],sum(x[i] for i,x in enumerate(t['baseline_confusion'])))
        self.assertEqual(len(e['source_members_sha256']),5)
if __name__=='__main__':unittest.main()
