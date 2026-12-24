import tempfile,unittest,sqlite3,zipfile
from pathlib import Path
from studio import Studio,ROOT,sha,parse,enc
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name);self.s=Studio(self.d/'x.sqlite');self.s.init();self.c=ROOT/'examples/contract.json';self.f=ROOT/'examples/rows.csv'
 def add(self,e=0,c=None,f=None):
  c=c or self.c;f=f or self.f;return self.s.intake(e,c,f,sha(c.read_bytes()),sha(f.read_bytes()))
 def fixed(self):
  p=self.d/'fixed.csv';p.write_text('id,category,score,code\nfictional-row-1,fictional-a,80,fictional-x\nfictional-row-2,fictional-a,90,fictional-z\nfictional-row-3,fictional-b,50,fictional-y\n');return p
 def test_full_held_review(self):
  self.add();r=self.s.review(1);k=r['review_sha256'];self.assertFalse(r['result']['ready']);self.assertEqual([x['failed_rows'] for x in r['result']['rules']],[1,1,1,2])
  with self.assertRaises(ValueError):self.s.export(k,self.d/'blocked.zip')
  self.s.approve(k);a=self.d/'a.zip';b=self.d/'b.zip';self.s.export(k,a);self.s.export(k,b);self.assertEqual(a.read_bytes(),b.read_bytes());self.assertTrue(self.s.verify(k,a)['verified'])
  with zipfile.ZipFile(a) as z:
   for n in z.namelist():self.assertNotIn(b'fictional-row-',z.read(n));self.assertNotIn(b'fictional-x',z.read(n))
  with self.assertRaises(FileExistsError):self.s.export(k,a)
  self.add(1,f=self.fixed());r2=self.s.review(2);self.assertTrue(r2['result']['ready']);self.assertEqual([x['failed_rows'] for x in r2['result']['rules']],[0,0,0,0])
  self.assertTrue(self.s.verify(k,a)['verified'])
 def test_missing_column(self):
  f=self.d/'missing.csv';f.write_text('id,category,score\nfictional-row-1,fictional-a,80\nfictional-row-2,fictional-b,90\nfictional-row-3,fictional-b,50\n');self.add(f=f);r=self.s.review(1)['result'];self.assertEqual(r['schema_fields']['missing'],['code']);self.assertEqual(r['rules'][-1]['status'],'missing_column');self.assertFalse(r['ready'])
 def test_duplicate_csv_formatting(self):
  self.add();f=self.d/'reordered.csv';f.write_text('category,id,score,code\n,fictional-row-3,50,fictional-y\nfictional-a,fictional-row-2,120,fictional-x\nfictional-a,fictional-row-1,80,fictional-x\n')
  with self.assertRaises(ValueError):self.add(1,f=f)
 def test_wrong_pin_and_nonfictional(self):
  with self.assertRaises(ValueError):self.s.intake(0,self.c,self.f,'0'*64,sha(self.f.read_bytes()))
  f=self.d/'invalid.csv';f.write_text('id,category,score,code\nreal-name,fictional-a,80,fictional-x\n')
  with self.assertRaises(ValueError):self.add(f=f)
  self.assertEqual(self.s.list()['packets'],[])
 def test_stale_and_deleted_revision(self):
  self.add();k=self.s.review(1)['review_sha256'];self.add(1,f=self.fixed())
  with self.assertRaises(ValueError):self.s.approve(k)
  with sqlite3.connect(self.s.db) as c:c.execute("DELETE FROM packets WHERE v=2")
  with self.assertRaises(ValueError):self.s.approve(k)
 def test_deleted_acknowledgment_and_resealed_forgery(self):
  self.add();k=self.s.review(1)['review_sha256'];self.s.approve(k)
  with sqlite3.connect(self.s.db) as c:c.execute("DELETE FROM approvals")
  with self.assertRaises(ValueError):self.s.approve(k)
 def test_resealed_forged_result(self):
  self.add();k=self.s.review(1)['review_sha256']
  with sqlite3.connect(self.s.db) as c:
   o=parse(c.execute("SELECT body FROM reviews").fetchone()[0]);o['result']['row_count']=True;b=enc(o);c.execute("UPDATE reviews SET id=?,body=?",(sha(b),b));self.s.reseal(c)
  with self.assertRaises(ValueError):self.s.list()
if __name__=='__main__':unittest.main()
