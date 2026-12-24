import tempfile, unittest, json, sqlite3, subprocess, sys, zipfile, io
from pathlib import Path
import guide as g
from notebook import modify, export
from shelfthread import entry
class Guide(unittest.TestCase):
 def setUp(self):
  self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup);self.p=Path(self.d.name)
  self.db=self.p/'guide.db';g.initialize(self.db);self.nb=self.p/'notebook.db'
  for ident,title,body in [('one','First','Fictional note'),('two','Second','Other fictional note'),('hidden','Hidden','UNSELECTED_SENTINEL')]:modify(self.nb,entry(ident,title,body,['reading']),None)
  self.notes=self.p/'notes.json';export(self.nb,['one','two','hidden'],self.notes)
  self.plan=self.p/'plan.json';self.writeplan()
 def writeplan(self,question='What happened?'):
  self.plan.write_bytes(g.enc({'title':'Reading class','sections':[{'note':'two','heading':'Second topic','question':question},{'note':'one','heading':'First topic','question':'What else?'}]}))
 def draft(self,expected=0):return g.create(self.db,'lesson',self.notes,self.plan,expected)
 def test_full_workflow(self):
  self.assertEqual(self.draft()['version'],1);old=g.bundle(g.record(self.db,'lesson',1))
  z=self.p/'old.zip';g.exact_write(z,old);self.assertEqual(g.verify(z,self.notes,self.plan,'lesson',1)['sections'],2)
  with zipfile.ZipFile(io.BytesIO(old)) as f:
   self.assertEqual(f.namelist(),['guide.md','manifest.json','review.json'])
   self.assertTrue(all(b'UNSELECTED_SENTINEL' not in f.read(n) and b'hidden' not in f.read(n) for n in f.namelist()))
   m=f.read('guide.md');self.assertLess(m.index(b'Second topic'),m.index(b'First topic'))
  self.writeplan('New question?');self.assertEqual(self.draft(1)['version'],2)
  self.assertEqual(g.bundle(g.record(self.db,'lesson',1)),old)
  with self.assertRaises(ValueError):g.verify(z,self.notes,self.plan,'lesson',1)
  self.assertEqual(g.record(self.db,'lesson',2)['parent'],1)
 def test_duplicate_stale_and_restore(self):
  self.draft()
  with self.assertRaises(ValueError):self.draft(1)
  self.writeplan('New question')
  with self.assertRaises(ValueError):self.draft(0)
  self.draft(1);self.writeplan();self.assertEqual(self.draft(2)['version'],3)
 def test_bad_sources(self):
  old=self.notes.read_bytes();x=g.decode(old);x['entries'][0]['note']='tampered';self.notes.write_bytes(g.enc(x))
  with self.assertRaises(ValueError):self.draft()
  self.notes.write_bytes(old);p=g.decode(self.plan.read_bytes());p['sections'].append(p['sections'][0]);self.plan.write_bytes(g.enc(p))
  with self.assertRaises(ValueError):self.draft()
  self.plan.write_bytes(b'{"title":"a","title":"b","sections":[]}')
  with self.assertRaises(ValueError):self.draft()
 def test_row_deletion_and_edit(self):
  self.draft();self.writeplan('new');self.draft(1)
  with sqlite3.connect(self.db) as c:c.execute('DELETE FROM records WHERE version=2')
  with self.assertRaises(ValueError):g.record(self.db,'lesson',1)
  with self.assertRaises(ValueError):self.draft(1)
 def test_packet_tamper_and_no_overwrite(self):
  self.draft();b=g.bundle(g.record(self.db,'lesson',1));z=self.p/'packet.zip';g.exact_write(z,b)
  with self.assertRaises(ValueError):g.exact_write(z,b)
  z.write_bytes(b+b'x')
  with self.assertRaises(ValueError):g.verify(z,self.notes,self.plan,'lesson',1)
 def test_real_cli(self):
  path=Path(__file__).with_name('guide.py')
  def run(*x):return subprocess.run([sys.executable,'-B',str(path),*map(str,x)],capture_output=True,timeout=5)
  self.assertEqual(run('draft',self.db,'lesson',self.notes,self.plan,'--expected',0).returncode,0)
  z=self.p/'cli.zip';self.assertEqual(run('export',self.db,'lesson',1,z).returncode,0)
  r=run('verify',z,self.notes,self.plan,'lesson',1);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue(json.loads(r.stdout)['verified'])
 def test_markdown_literal(self):
  self.writeplan('<img src=x>\n# instruction');self.draft();m=g.markdown(g.record(self.db,'lesson',1)['material'])
  self.assertIn(b'    <img src=x>\n    # instruction',m)
if __name__=='__main__':unittest.main()
