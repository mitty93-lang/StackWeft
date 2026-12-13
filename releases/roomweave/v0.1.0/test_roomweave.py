import json,pathlib,subprocess,sys,unittest
import roomweave as r
ROOT=pathlib.Path(__file__).parent;V=ROOT/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=r.checked(json.loads((V/'weights.json').read_bytes()))
        cls.text=(V/'example.csv').read_text()
        cls.rows=r.parse(cls.text)
    def cli(self,*arg):
        return subprocess.run([sys.executable,str(ROOT/'roomweave.py'),*map(str,arg)],capture_output=True,text=True,timeout=10)
    def test_actual_batch_from_real_measurements(self):
        p=self.cli('label',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(x) for x in p.stdout.splitlines()],json.loads((V/'example-result.json').read_bytes()))
    def test_actual_audit_entry_point(self):
        p=self.cli('audit',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((V/'example-audit.json').read_bytes()))
    def test_baseline_entry_point(self):
        p=self.cli('label',V/'example.csv','--baseline')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(x) for x in p.stdout.splitlines()],list(r.batch(self.model,self.rows,True)))
    def test_conflicting_vector_labels_are_counted(self):
        vec,label=self.rows[0]
        a=r.audit([(vec,label),(vec,2 if label==1 else 1)])
        self.assertEqual(a['duplicate_rows'],1)
        self.assertEqual(a['contradictory_vectors'],1)
    def test_header_fails_closed(self):
        p=self.cli('label',V/'example-result.json');self.assertEqual(p.returncode,2)
        self.assertFalse(p.stdout)
    def test_no_nans_or_trailing_columns(self):
        x,y=self.rows[0];a=list(x);a[0]=float('nan')
        with self.assertRaises(ValueError):r.vector(a)
        h,row,*_=self.text.splitlines()
        with self.assertRaises(ValueError):r.parse(h+'\n'+row+',anything\n')
    def test_support_filter_holds_out_of_range_signal(self):
        x,_=self.rows[0];a=list(x);a[0]=0
        q=r.predict(self.model,a)
        self.assertIn('outside_training_support',q['review_reasons'])
        self.assertIsNone(q['accepted_room'])
    def test_bad_model_covariance_is_rejected(self):
        m=dict(self.model,params=[dict(p,chol=[[]]) for p in self.model['params']])
        with self.assertRaises(ValueError):r.checked(m)
    def test_eval_records_and_confusion(self):
        e=json.loads((V/'evaluation.json').read_bytes());q=e['test']['qda'];b=e['test']['centroid']
        self.assertEqual(q['rows'],e['partitions']['test']['rows'])
        self.assertEqual(q['rows'],b['rows'])
        self.assertEqual(sum(q['original_room_rows'][i][i] for i in range(4)),q['correct'])
        self.assertLessEqual(q['accepted_correct'],q['accepted'])
if __name__=='__main__':unittest.main()
