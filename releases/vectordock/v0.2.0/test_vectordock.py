import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import vectordock as v
R=Path('verified-run')
def get(n):return json.loads((R/(n+'.json')).read_text())
class VectorDock(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
  self.d=Path(self.t.name);self.db=self.d/'vectors.db'
  self.e=get('evaluation')
 def cli(self,*args):
  return subprocess.run([sys.executable,'-B','vectordock.py',*map(str,args)],capture_output=True,text=True)
 def put(self,x):
  p=self.d/'input.json';p.write_text(v.enc(x));return self.cli('upsert',self.db,'ozone-archive',p)
 def load(self,metric=None):
  self.assertEqual(self.cli('create',self.db,'ozone-archive',self.e['dimensions'],metric or self.e['selected']).returncode,0)
  self.assertEqual(self.cli('upsert',self.db,'ozone-archive',R/'fixture-batch.json').returncode,0)
 def query(self,**kwargs):
  p=self.cli('query',self.db,'ozone-archive',R/'fixture-query.json','--where',json.dumps(kwargs))
  self.assertEqual(p.returncode,0,p.stderr);return json.loads(p.stdout)
 def test_persistent_exact_query(self):
  self.load();self.assertEqual(self.query(year=1998),get('fixture-result'))
 def test_real_full_vector_set_all_metrics(self):
  rows=get('weights')['vectors'];q=get('fixture-query')
  for m in v.METRICS:
   db=self.d/(m+'.sqlite');s=v.dbopen(db)
   v.create(s,'archive',self.e['dimensions'],m);v.put(s,'archive',rows);s.close()
   s=v.dbopen(db,False);out=v.query(s,'archive',q,15,{'year':2001})['hits'];s.close()
   self.assertEqual(len(out),15);self.assertEqual({r['metadata']['year'] for r in out},{2001})
   self.assertEqual([r['distance'] for r in out],sorted(r['distance'] for r in out))
 def test_invalid_atomic_batch(self):
  self.load();before=self.query()
  a=get('fixture-batch')[0];b={**a,'id':'brand-new','vector':[1]}
  self.assertEqual(self.put([{**a,'metadata':{'change':1}},b]).returncode,2)
  self.assertEqual(self.query(),before)
 def test_duplicate_batch_rejected(self):
  self.load();a=get('fixture-batch')[0];self.assertEqual(self.put([a,a]).returncode,2)
 def test_type_exact_filter(self):
  self.load();self.assertFalse(self.query(year='1998')['hits'])
 def test_zero_cosine_rejected(self):
  self.load('cosine');a=get('fixture-batch')[0];a['vector']=[0]*self.e['dimensions'];self.assertEqual(self.put([a]).returncode,2)
 def test_delete(self):
  self.load();k=self.query()['hits'][0]['id']
  p=self.cli('delete',self.db,'ozone-archive',k);self.assertEqual(json.loads(p.stdout),{'deleted':1})
  self.assertNotIn(k,{r['id'] for r in self.query()['hits']})
 def test_listing(self):
  self.load();p=self.cli('list',self.db);self.assertEqual(json.loads(p.stdout)[0]['metric'], self.e['selected'])
 def test_distance_semantics(self):
  self.assertEqual(v.dist([1,0],[2,0],'cosine'),0)
  self.assertEqual(v.dist([1,0],[2,0],'l2'),1)
  self.assertEqual(v.dist([1,0],[2,0],'dot'),-2)
 def test_top_k_limit(self):
  self.load();self.assertEqual(self.cli('query',self.db,'ozone-archive',R/'fixture-query.json','--top',1001).returncode,2)
 def test_import_full_model_cli(self):
  self.assertEqual(self.cli('create',self.db,'ozone-archive',self.e['dimensions'],self.e['selected']).returncode,0)
  p=self.cli('import-model',self.db,'ozone-archive',R/'weights.json');self.assertEqual(p.returncode,0,p.stderr)
  self.assertEqual(json.loads(p.stdout)['upserted'],self.e['reference_vectors'])
  self.assertEqual(len(self.query(year=2001)['hits']),5)
 def test_distinct_heldout(self):
  self.assertGreater(self.e['holdout'],0);self.assertEqual(self.e['source_sha256'],'b0ff07fc723325743441dac8239ed1de6c9e1410afc40cb50cc273bd4b359325')
  self.assertNotIn(2004,{r['metadata']['year'] for r in get('weights')['vectors']})
if __name__=='__main__':unittest.main()

