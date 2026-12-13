import json,pathlib,subprocess,sys,unittest
import slumptrace as s
R=pathlib.Path(__file__).parent;V=R/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=s.validate(json.loads((V/'weights.json').read_bytes()))
        cls.raw=(V/'example.csv').read_text()
        cls.rows=s.parse(cls.raw)
    def cli(self,*args):
        return subprocess.run([sys.executable,str(R/'slumptrace.py'),*map(str,args)],capture_output=True,text=True,timeout=12)
    def test_real_audit_cli(self):
        p=self.cli('audit',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((V/'example-audit.json').read_bytes()))
    def test_real_review_cli(self):
        p=self.cli('review',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual([json.loads(v) for v in p.stdout.splitlines()],json.loads((V/'example-result.json').read_bytes()))
    def test_best_evidenced_default_is_water_only(self):
        result=list(s.review(self.model,self.rows))
        self.assertTrue(all(r['default_method']=='water_only' for r in result))
        self.assertTrue(all(r['default_flow_estimate_cm']==r['water_only_baseline_cm'] or 'water' in r['outside_training_ingredients'] for r in result))
    def test_bad_input_cli_fails_closed(self):
        p=self.cli('review',V/'evaluation.json');self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
    def test_duplicate_ids_are_not_silently_dropped(self):
        suffix=self.raw.strip().splitlines()[-1]+'\n'
        with self.assertRaises(ValueError):s.parse(self.raw+suffix)
    def test_duplicate_mixture_detected_with_distinct_id(self):
        label,x,y=self.rows[0]
        a=s.audit([(label,x,y),('duplicate_observation',x,y)])
        self.assertEqual(a['equal_ingredient_groups'][0]['distinct_flow_measurements'],1)
        self.assertEqual(a['equal_ingredient_groups'][0]['batch_ids'],[label,'duplicate_observation'])
    def test_nan_and_negative_rejected(self):
        root=list(self.rows[0][1])
        for value in (-1,float('nan')):
            a=root.copy();a[0]=value
            with self.assertRaises(ValueError):s.inputs(a)
    def test_extrapolation_abstains_on_range_guard(self):
        res=s.predict(self.model,[1000,*self.rows[0][1][1:]])
        self.assertIsNone(res['flow_estimate_cm']);self.assertIn('cement',res['outside_training_ingredients'])
    def test_malformed_weights_rejected(self):
        f=dict(self.model['fit'],scale=[0.])
        with self.assertRaises(ValueError):s.validate(dict(self.model,fit=f))
    def test_evidence_and_holdout_count(self):
        e=json.loads((V/'evaluation.json').read_bytes())
        self.assertEqual(e['splits']['test']['rows'],25)
        self.assertEqual(e['test']['model_all']['rows'],25)
        self.assertTrue(all(r['source_id']>=79 for r in e['holdout_predictions']))
        self.assertEqual(e['included_test_in_range'],sum(r['flow_estimate_cm'] is not None for r in e['holdout_predictions']))
if __name__=='__main__':unittest.main()
