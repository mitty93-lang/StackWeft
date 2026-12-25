import tempfile,unittest,subprocess,sys,zipfile,io,shutil
from pathlib import Path
import portfolio as p,demo,package
class Desk(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name)/'demo';self.q=demo.setup(self.d);self.a=(self.d/'before',self.d/'after',self.d/'request.json')
 def tearDown(self):self.t.cleanup()
 def test_literal_reference(self):
  r,_,_=p.output(*self.a);self.assertEqual(r['totals'],{'before_findings':4,'after_findings':4,'introduced':3,'resolved':2,'retained':1,'removed_findings':1,'new_pages':1,'removed_pages':1});self.assertEqual([x['status']for x in r['pages']],['compared','compared','new_page','removed_page','unchanged_bytes'])
  self.assertEqual([x['rule']for x in r['pages'][2]['introduced']],['broken-reference','missing-link-name'])
  self.assertEqual(r['pages'][3]['resolved'],[])
 def test_order_and_reverse(self):
  q=dict(self.q,pages=list(reversed(self.q['pages'])));r=p.matrix(self.a[0],self.a[1],p.enc(q));self.assertEqual(r['pages'][0]['path'],'stable.html')
  q=dict(self.q,pages=[dict(x,before_sha256=x['after_sha256'],after_sha256=x['before_sha256'])for x in self.q['pages']]);r=p.matrix(self.a[1],self.a[0],p.enc(q));self.assertEqual(r['totals']['introduced'],3);self.assertEqual(r['totals']['resolved'],1);self.assertEqual(r['totals']['removed_findings'],2)
 def test_pin_absent_alias_and_traversal(self):
  x=self.q['pages'][0]
  for q in [dict(self.q,pages=[x,x]),dict(self.q,pages=[x,dict(x,path='LESSON.html')]),dict(self.q,pages=[dict(x,path='../lesson.html')]),dict(self.q,pages=[dict(x,before_sha256='0'*64)]),dict(self.q,pages=[dict(x,before_sha256=None)]),dict(self.q,pages=[dict(x,before_sha256=True)])]:
   with self.assertRaises(ValueError):p.matrix(self.a[0],self.a[1],p.enc(q))
  f=self.a[0]/'lesson.html';raw=f.read_bytes();f.unlink();target=self.d/'original.html';target.write_bytes(raw);f.symlink_to(target)
  with self.assertRaises(ValueError):p.output(*self.a)
 def test_actual_cli_and_replay(self):
  pre=demo.call('preview',*self.a);out=self.d/'packet.zip';result=demo.call('export',*self.a,pre['confirmation'],out);self.assertEqual(result,demo.call('verify',*self.a,out))
  def held(*a):self.assertEqual(subprocess.run([sys.executable,'-OB',str(Path(p.__file__)),*map(str,a)],capture_output=True).returncode,2)
  held('export',*self.a,'0'*64,self.d/'h.zip');self.assertFalse((self.d/'h.zip').exists())
  held('export',*self.a,pre['confirmation'],out)
  bad=self.d/'bad.zip';bad.write_bytes(out.read_bytes()+b'x');held('verify',*self.a,bad)
  self.a[2].write_bytes(p.enc(dict(self.q,title='<script>literal</script>')))
  held('verify',*self.a,out)
  _,_,b=p.output(*self.a)
  with zipfile.ZipFile(io.BytesIO(b))as z:
   self.assertEqual(set(z.namelist()),{'portfolio.json','review.html','SHA256SUMS'});self.assertIn(b'&lt;script&gt;literal&lt;/script&gt;',z.read('review.html'));self.assertNotIn(b'<img id="flower"',z.read('review.html'))
 def test_packager(self):
  a=self.d/'a.zip';b=self.d/'b.zip';self.assertEqual(package.build(a),package.build(b));self.assertEqual(a.read_bytes(),b.read_bytes())
  dest=self.d/'source';shutil.copytree(package.ROOT,dest)
  m=dest/'SHA256SUMS';raw=m.read_bytes();m.write_bytes(bytes([10]).join(raw.splitlines()[1:])+bytes([10]))
  def held():
   result=subprocess.run([sys.executable,'-OB',str(dest/'package.py'),str(self.d/'rejected.zip')],capture_output=True);self.assertNotEqual(result.returncode,0);self.assertFalse((self.d/'rejected.zip').exists())
  held();m.unlink();m.symlink_to(package.ROOT/'SHA256SUMS');held()
  m.unlink();m.write_bytes(raw);n=dest/'upstream/anchoraccess.py';n.unlink();n.symlink_to(package.ROOT/'upstream/anchoraccess.py');held()
if __name__=='__main__':unittest.main()
