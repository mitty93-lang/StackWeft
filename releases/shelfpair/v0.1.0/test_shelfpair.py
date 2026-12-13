import csv, json, pathlib, subprocess, sys, unittest
import shelfpair as s
R=pathlib.Path(__file__).parent
V=R/'verified-run'

class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=s.validate(json.loads((V/'weights.json').read_bytes()))
        cls.req=json.loads((V/'example.json').read_bytes())
    def cli(self,*args):
        return subprocess.run([sys.executable,str(R/'shelfpair.py'),*map(str,args)],timeout=15,capture_output=True,text=True)
    def test_real_rank_cli(self):
        p=self.cli('rank',V/'example.json')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((V/'example-result.json').read_bytes()))
    def test_real_availability_batch_cli(self):
        p=self.cli('batch',V/'example-baskets.csv',V/'example-catalog.csv')
        self.assertEqual(p.returncode,0,p.stderr)
        result=json.loads(p.stdout)
        self.assertEqual(result,json.loads((V/'example-batch-result.json').read_bytes()))
        flags={r['sku']:r['available'] for r in csv.DictReader((V/'example-catalog.csv').read_text().splitlines())}
        suggested=result['baskets'][0]['suggestions']
        self.assertGreater(len(suggested),0)
        self.assertTrue(all(flags[r['sku']]=='1' for r in suggested))
    def test_availability_filters_before_truncation(self):
        x=s.predict(self.model,self.req)
        selected={x['recommendations'][-1]['sku']}
        result=s.predict(self.model,dict(self.req,limit=1),allowed=selected)
        self.assertEqual([r['sku'] for r in result['recommendations']],list(selected))
    def test_excludes_already_in_basket_and_duplicates(self):
        dup={'items':self.req['items']*2}
        result=s.predict(self.model,dup)
        self.assertLessEqual(len(result['recommendations']),5)
        self.assertEqual(len(set(x['sku'] for x in result['recommendations'])),len(result['recommendations']))
        self.assertFalse(set(self.req['items']) & {x['sku'] for x in result['recommendations']})
    def test_cold_start_has_no_invented_relations(self):
        unknown=next(str(i) for i in range(10000,11000) if str(i) not in self.model['items'])
        self.assertEqual(s.predict(self.model,{'items':[unknown]}),
                         {'known_items':[],'unknown_items':[unknown],'recommendations':[]})
    def test_popularity_baseline_has_no_pair_claim(self):
        x=s.predict(self.model,dict(self.req,baseline=True))
        self.assertTrue(all(r['related_to'] is None and r['pair_baskets']==0 for r in x['recommendations']))
    def test_bad_input_fails_closed(self):
        p=self.cli('rank',V/'example-baskets.csv')
        self.assertEqual(p.returncode,2); self.assertFalse(p.stdout)
        for req in ({'items':[]},{'items':self.req['items'],'limit':True},{'items':self.req['items'],'bad':'x'}):
            with self.assertRaises(ValueError):s.predict(self.model,req)
    def test_catalog_rejects_duplicate_key(self):
        sku=self.model['items'][0]
        with self.assertRaises(ValueError):s.annotated_plan(self.model,f'sku,available\n{sku},1\n{sku},0\n',2)
    def test_bad_model_counts_rejected(self):
        with self.assertRaises(ValueError):s.validate(dict(self.model,pairs=[[]]))
    def test_exact_holdout_receipt(self):
        ev=json.loads((V/'evaluation.json').read_bytes());a=ev['heldout']['model'];b=ev['heldout']['popularity']
        self.assertEqual(a['baskets'],ev['partitions']['test']['eligible_completion_baskets'])
        self.assertEqual(a['baskets'],b['baskets'])
        self.assertEqual(a['hit_rate_at_5'],round(a['hits_at_5']/a['baskets'],8))
        self.assertGreater(a['hits_at_5'],b['hits_at_5'])
if __name__=='__main__':unittest.main()
