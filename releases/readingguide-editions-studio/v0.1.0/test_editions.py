import unittest,tempfile,subprocess,json,zipfile,sys,shutil,hashlib
from pathlib import Path
import demo,editions as m
ROOT=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 @classmethod
 def setUpClass(c):
  c.tmp=tempfile.TemporaryDirectory();c.d=Path(c.tmp.name)/'native';c.base,c.key=demo.setup(c.d)
 @classmethod
 def tearDownClass(c):c.tmp.cleanup()
 def cli(self,*args):return subprocess.run([sys.executable,'-B',str(ROOT/'editions.py'),*map(str,args)],capture_output=True,text=True)
 def pre(self,role,key=None):
  o=[]if key is None else ['--facilitator-file',key];r=self.cli('preview',role,*self.base,*o);self.assertEqual(r.returncode,0,r.stderr);return json.loads(r.stdout)
 def test_native_participant_facilitator_and_exact_replay(self):
  a=self.pre('participant');b=self.pre('facilitator',self.key);self.assertNotEqual(a['confirmation'],b['confirmation'])
  self.assertEqual([s['heading']for s in a['edition']['sections']],['Observe patterns','Compare observations']);self.assertEqual([s['note_id']for s in b['edition']['sections']],['cloud','pond'])
  self.assertNotIn('facilitator_sha256',a['edition']);self.assertTrue(all('discussion_points'not in s for s in a['edition']['sections']));self.assertTrue(all('discussion_points'in s for s in b['edition']['sections']))
  for role,pre,opts in [('participant',a,[]),('facilitator',b,['--facilitator-file',self.key])]:
   out=self.d/(role+'.zip');r=self.cli('export',role,*self.base,pre['confirmation'],out,*opts);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(self.cli('verify',role,*self.base,out,*opts).returncode,0);self.assertEqual(self.cli('export',role,*self.base,pre['confirmation'],out,*opts).returncode,2)
   with zipfile.ZipFile(out)as z:
    self.assertEqual(sorted(z.namelist()),['SHA256SUMS','edition.json','reading.html'])
    for n in ('edition.json','reading.html'):
     data=z.read(n);self.assertNotIn(b'This intentionally unselected note',data);self.assertIn(b'Observe patterns',data);self.assertEqual(b'FACILITATOR ONLY' in data,role=='facilitator')
   self.assertEqual(m.sha(Path(self.base[0]).read_bytes()),self.base[1])
  self.assertEqual(self.cli('verify','participant',*self.base,self.d/'facilitator.zip').returncode,2)
 def test_role_and_key_binding(self):
  p=self.pre('participant');f=self.pre('facilitator',self.key);out=self.d/'wrong.zip'
  self.assertEqual(self.cli('preview','participant',*self.base,'--facilitator-file',self.key).returncode,2)
  self.assertEqual(self.cli('preview','facilitator',*self.base).returncode,2)
  self.assertEqual(self.cli('export','facilitator',*self.base,p['confirmation'],out,'--facilitator-file',self.key).returncode,2);self.assertFalse(out.exists())
  self.assertEqual(self.cli('export','participant',*self.base,f['confirmation'],out).returncode,2);self.assertFalse(out.exists())
 def test_bad_keys_and_stale(self):
  pre=self.pre('facilitator',self.key);bad=self.d/'wrong-key.json';out=self.d/'bad.zip'
  for k,v in [('note_id','unused'),('note_revision','0'*64),('question_sha256','0'*64),('discussion_points',[]),('discussion_points',[True]),('discussion_points',['a']*9)]:
   x=json.loads(self.key.read_text());x['sections'][0][k]=v;bad.write_text(json.dumps(x));self.assertEqual(self.cli('export','facilitator',*self.base,pre['confirmation'],out,'--facilitator-file',bad).returncode,2);self.assertFalse(out.exists())
  for f in ('omit','duplicate','pin'):
   x=json.loads(self.key.read_text())
   if f=='omit':x['sections'].pop()
   elif f=='duplicate':x['sections'][1]=x['sections'][0]
   else:x['guide_sha256']='0'*64
   bad.write_text(json.dumps(x));self.assertEqual(self.cli('preview','facilitator',*self.base,'--facilitator-file',bad).returncode,2)
  bad.write_text('{"guide_sha256":"a","guide_sha256":"b","sections":[]}');self.assertEqual(self.cli('preview','facilitator',*self.base,'--facilitator-file',bad).returncode,2)
  x=json.loads(self.key.read_text());x['sections'][0]['discussion_points']=['Changed authored point'];bad.write_text(json.dumps(x));self.assertEqual(self.cli('export','facilitator',*self.base,pre['confirmation'],out,'--facilitator-file',bad).returncode,2);self.assertFalse(out.exists())
 def test_literal_and_exact_original_replay(self):
  x=json.loads(self.key.read_text());x['sections'][0]['discussion_points']=['<script>literal</script>'];key=self.d/'literal.json';key.write_text(json.dumps(x));pre=self.pre('facilitator',key);out=self.d/'literal.zip';self.assertEqual(self.cli('export','facilitator',*self.base,pre['confirmation'],out,'--facilitator-file',key).returncode,0)
  with zipfile.ZipFile(out)as z:h=z.read('reading.html');self.assertIn(b'&lt;script&gt;',h);self.assertNotIn(b'<script>',h)
  tamper=self.d/'tampered.zip';tamper.write_bytes(out.read_bytes()+b'extra');self.assertEqual(self.cli('verify','facilitator',*self.base,tamper,'--facilitator-file',key).returncode,2)
  b=list(self.base);b[1]='0'*64;self.assertEqual(self.cli('preview','participant',*b).returncode,2)
  # Valid new plan changes the independent reconstruction; an old guide cannot be accepted.
  altered=self.d/'altered-plan.json';spec=json.loads(Path(b[3]).read_text());spec['sections'][0]['question']='Changed question';altered.write_text(json.dumps(spec));b=list(self.base);b[3]=altered;self.assertEqual(self.cli('preview','participant',*b).returncode,2)
  link=self.d/'guide-link.zip';link.symlink_to(self.base[0]);b=list(self.base);b[0]=link;self.assertEqual(self.cli('preview','participant',*b).returncode,2)
 def test_facilitator_changes_cannot_change_participant(self):
  first=self.pre('participant');x=json.loads(self.key.read_text());x['sections'][0]['discussion_points']=['New independent teacher note'];key=self.d/'updated-key.json';key.write_text(json.dumps(x));self.assertNotEqual(self.pre('facilitator',key)['confirmation'],self.pre('facilitator',self.key)['confirmation']);self.assertEqual(self.pre('participant'),first)
 def test_packager_manifest_guards(self):
  c=self.d/'copy';shutil.copytree(ROOT,c);p=c/'SHA256SUMS';orig=p.read_bytes();out=self.d/'bad-package.zip'
  def build():return subprocess.run([sys.executable,'-OB',str(c/'package.py'),str(out)],capture_output=True)
  p.write_bytes(b''.join(x for x in orig.splitlines(keepends=True)if not x.endswith(b'  editions.py\n')));self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
  p.unlink();p.mkdir();self.assertNotEqual(build().returncode,0);p.rmdir();q=c/'saved';q.write_bytes(orig);p.symlink_to(q);self.assertNotEqual(build().returncode,0);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
