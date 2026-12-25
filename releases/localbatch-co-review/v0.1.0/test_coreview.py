import unittest,tempfile,subprocess,json,zipfile,sys,os,shutil,hashlib
from pathlib import Path
import demo,coreview as s
ROOT=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  source=os.environ.get('LOCALBATCH_DEMO_PACKET')
  if not source:raise RuntimeError("Set LOCALBATCH_DEMO_PACKET to independently supplied exact original demo delivery ZIP")
  c.tmp=tempfile.TemporaryDirectory();c.d=Path(c.tmp.name)/'native';c.base,c.key,c.comp=demo.setup(source,c.d)
 @classmethod
 def tearDownClass(c):c.tmp.cleanup()
 def cli(self,*a):return subprocess.run([sys.executable,'-B',str(ROOT/'coreview.py'),*map(str,a)],capture_output=True,text=True)
 def pre(self,key=None):
  r=self.cli('preview',*self.base,key or self.key);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
 def test_real_native_fixture_and_independent_row_witnesses(self):
  r=self.comp['comparison'];self.assertEqual(r['delivery_rows'],4213);self.assertEqual(r['selected_union_rows'],8);self.assertEqual(r['unselected_rows'],4205);self.assertEqual(r['status_counts'],dict(agreement=2,conflict_hold=2,left_only=2,right_only=2))
  expected=[('sparseloom-batch.json',1,'left_only'),('sparseloom-batch.json',2,'agreement'),('sparseloom-batch.json',3,'conflict_hold'),('sparseloom-batch.json',4,'right_only'),('weightvault-batch-4.json',973,'right_only'),('weightvault-batch-4.json',974,'left_only'),('weightvault-batch-4.json',975,'agreement'),('weightvault-batch-4.json',976,'conflict_hold')]
  self.assertEqual([(x['source_name'],x['source_row'],x['status'])for x in r['rows']],expected)
  self.assertEqual([x['model_row']for x in r['rows']],[1,2,3,4,3973,3974,3975,3976]);self.assertEqual({x['model']for x in r['rows']},{'sparseloom','weightvault'});self.assertTrue(all('result'not in x for x in r['rows']))
 def test_explicit_decisions_and_exact_replay(self):
  pre=self.pre();r=pre['reconciliation'];self.assertFalse(r['approval_created']);self.assertFalse(r['prediction_values_included']);self.assertEqual((r['conflicts_chosen'],r['conflicts_held']),(1,1))
  left,right=[x for x in r['rows']if x['status']=='conflict_hold'];self.assertEqual((left['left_tag'],left['right_tag'],left['selected_conflict_tag'],left['disposition']),('reviewed','flagged','flagged','explicit_right'));self.assertEqual((right['left_tag'],right['right_tag'],right['selected_conflict_tag'],right['disposition']),('flagged','deferred',None,'hold'))
  out=self.d/'review.zip';x=self.cli('export',*self.base,self.key,pre['confirmation'],out);self.assertEqual(x.returncode,0,x.stderr);self.assertEqual(self.cli('verify',*self.base,self.key,out).returncode,0);self.assertEqual(self.cli('export',*self.base,self.key,pre['confirmation'],out).returncode,2)
  with zipfile.ZipFile(out)as z:self.assertEqual(sorted(z.namelist()),['SHA256SUMS','annotations.csv','reconciliation.json','review.html']);self.assertNotIn(b'"result":',z.read('reconciliation.json'));self.assertNotIn(b'result_json',z.read('annotations.csv'))
  self.assertEqual(s.sha(Path(self.base[0]).read_bytes()),self.base[1])
 def test_wrong_selection_pin_and_overlap_hold(self):
  b=list(self.base);b[3]='0'*64;self.assertEqual(self.cli('compare',*b).returncode,2)
  b=list(self.base);b[1]='0'*64;self.assertEqual(self.cli('compare',*b).returncode,2)
  x=json.loads(Path(self.base[2]).read_text());x['items'].append(x['items'][0]);p=self.d/'overlap.json';p.write_text(json.dumps(x));b=list(self.base);b[2]=p;b[3]=s.sha(p.read_bytes());self.assertEqual(self.cli('compare',*b).returncode,2)
  x['items'].pop();x['items'][0]['first']=True;p.write_text(json.dumps(x));b[3]=s.sha(p.read_bytes());self.assertEqual(self.cli('compare',*b).returncode,2)
 def test_bad_resolution_and_stale_confirmation_hold(self):
  p=self.d/'bad.json';out=self.d/'bad.zip';pre=self.pre()
  for k,v in [('source_name','unknown'),('source_row',True),('source_row',1),('choice','approve')]:
   x=json.loads(self.key.read_text());x['decisions'][0][k]=v;p.write_text(json.dumps(x));self.assertEqual(self.cli('export',*self.base,p,pre['confirmation'],out).returncode,2);self.assertFalse(out.exists())
  for case in ('omit','duplicate','pin'):
   x=json.loads(self.key.read_text())
   if case=='omit':x['decisions'].pop()
   elif case=='duplicate':x['decisions'][1]=x['decisions'][0]
   else:x['comparison_sha256']='0'*64
   p.write_text(json.dumps(x));self.assertEqual(self.cli('preview',*self.base,p).returncode,2)
  x=json.loads(self.key.read_text());x['decisions'][0]['choice']='left';p.write_text(json.dumps(x));self.assertEqual(self.cli('export',*self.base,p,pre['confirmation'],out).returncode,2);self.assertFalse(out.exists())
 def test_reordered_resolution_and_transport_tamper(self):
  x=json.loads(self.key.read_text());x['decisions'].reverse();p=self.d/'reversed.json';p.write_text(json.dumps(x));r=self.pre(p);self.assertEqual(r['reconciliation']['rows'],self.pre()['reconciliation']['rows']);self.assertNotEqual(r['confirmation'],self.pre()['confirmation'])
  out=self.d/'reverse.zip';self.assertEqual(self.cli('export',*self.base,p,r['confirmation'],out).returncode,0)
  alt=self.d/'altered.zip';alt.write_bytes(out.read_bytes()+b'junk');self.assertEqual(self.cli('verify',*self.base,p,alt).returncode,2)
  link=self.d/'selection-link';link.symlink_to(self.base[2]);b=list(self.base);b[2]=link;self.assertEqual(self.cli('compare',*b).returncode,2)
 def test_zero_conflict_and_swapped_roles(self):
  b=list(self.base);b[4]=b[2];b[5]=b[3]
  c=self.cli('compare',*b);self.assertEqual(c.returncode,0,c.stderr);comp=json.loads(c.stdout)
  self.assertEqual(comp['comparison']['status_counts'],dict(agreement=6,conflict_hold=0,left_only=0,right_only=0))
  p=self.d/'zero.json';p.write_text(json.dumps({'comparison_sha256':comp['comparison_sha256'],'decisions':[]}));r=self.cli('preview',*b,p);self.assertEqual(r.returncode,0,r.stderr)
  q=json.loads(r.stdout)['reconciliation'];self.assertFalse(q['approval_created']);self.assertEqual(q['conflicts_chosen'],0);self.assertTrue(all(x['selected_conflict_tag']is None for x in q['rows']))
  b=list(self.base);b[2],b[4]=b[4],b[2];b[3],b[5]=b[5],b[3];c=self.cli('compare',*b);self.assertEqual(c.returncode,0,c.stderr);other=json.loads(c.stdout)
  self.assertNotEqual(other['comparison_sha256'],self.comp['comparison_sha256']);self.assertEqual(other['comparison']['status_counts'],self.comp['comparison']['status_counts']);self.assertEqual([(x['left_tag'],x['right_tag'])for x in other['comparison']['rows']],[(x['right_tag'],x['left_tag'])for x in self.comp['comparison']['rows']])
 def test_packager_manifest_guards(self):
  c=self.d/'copy';shutil.copytree(ROOT,c);p=c/'SHA256SUMS';orig=p.read_bytes();out=self.d/'bad-package.zip'
  def build():return subprocess.run([sys.executable,'-OB',str(c/'package.py'),str(out)],capture_output=True)
  p.write_bytes(b''.join(x for x in orig.splitlines(keepends=True)if not x.endswith(b'  coreview.py\n')));self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
  p.unlink();p.mkdir();self.assertNotEqual(build().returncode,0);p.rmdir();q=c/'saved';q.write_bytes(orig);p.symlink_to(q);self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
