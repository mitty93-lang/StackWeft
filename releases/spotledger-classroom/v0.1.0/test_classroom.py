import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile
from fractions import Fraction
from pathlib import Path
import classroom as c
P=Path(__file__).with_name('classroom.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Classroom(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={p.stem:self.d/p.name for p in F.glob('*')}
  for p in F.glob('*'):self.paths[p.stem].write_bytes(p.read_bytes())
  q=self.paths['challenge'];a=self.paths['answer'];self.head=self.runx('init',q,'--pin',sha(q.read_bytes()),'--answer-pin',sha(a.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def submit(self,k):
  p=self.paths[k];self.head=self.runx('submit',k,p,'--pin',sha(p.read_bytes()),'--head',self.head)['head']
 def test_workflow(self):
  q=self.runx('challenge','--head',self.head);self.assertNotIn('labels',q['challenge']);self.assertFalse(self.runx('status','--head',self.head)['answer_revealed'])
  out=self.d/'report.zip';self.runx('report','--head',self.head,fail=True);self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
  self.runx('reveal',self.paths['answer'],'--head',self.head,fail=True)
  self.submit('strong');self.runx('reveal',self.paths['answer'],'--head',self.head,fail=True)
  p=self.paths['strong'];self.runx('submit','strong',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  self.submit('weak');a=self.paths['answer'];bad=self.d/'bad.json';bad.write_bytes(a.read_bytes()+b' ');self.runx('reveal',bad,'--head',self.head,fail=True)
  self.head=self.runx('reveal',a,'--head',self.head)['head'];r=self.runx('report','--head',self.head)
  self.assertEqual(r['constant_half']['brier_exact'],'1/4')
  self.assertEqual(r['attempts']['strong']['metrics']['brier_exact'],'29/300')
  self.assertEqual(r['attempts']['weak']['metrics']['brier_exact'],'63/100')
  self.assertEqual(r['attempts']['strong']['brier_delta_vs_half'],'-23/150')
  self.assertEqual(r['attempts']['strong']['metrics']['selected_ids'],['a','b']);self.assertEqual(r['attempts']['strong']['metrics']['selected_true'],2)
  self.assertEqual(r['attempts']['weak']['metrics']['selected_ids'],['d','c']);self.assertEqual(r['attempts']['weak']['metrics']['selected_true'],0)
  self.assertEqual(r['constant_half']['selected_ids'],['a','b']);self.runx('reveal',a,'--head',self.head,fail=True)
  self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'report.json','review.html','SHA256SUMS'})
   self.assertEqual(json.loads(z.read('report.json')),r)
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  same=self.d/'same.zip';self.runx('export',same,'--head',self.head);self.assertEqual(same.read_bytes(),raw);same.write_bytes(raw+b'x');self.runx('verify',same,'--head',self.head,fail=True)
  self.runx('export',out,'--head',self.head,fail=True)
 def test_reference_all_probabilities(self):
  # Single fictional case: exhaustive independent squared error/bucket oracle.
  q={'cases':[{'id':'a','prompt':'A fictional bead.'}]};n=0
  for p in range(1001):
   for y in (False,True):
    r=c.metrics(q,b'fictional',{'a':p},{'a':y},1)
    expected=(Fraction(p,1000)-int(y))**2;self.assertEqual(Fraction(r['brier_exact']),expected)
    bucket=min(p//200,4);self.assertEqual([v['count'] for v in r['calibration']],[int(j==bucket) for j in range(5)])
    self.assertEqual(r['selected_true'],int(y));n+=1
  self.assertEqual(n,2002)
 def test_invalid_submissions(self):
  p=self.paths['strong'];raw=p.read_bytes()
  for k in ('bool','float','missing','extra','wrong-pin','negative','large'):
   q=json.loads(raw);v=q['probabilities_thousandths']
   if k=='bool':v['a']=True
   if k=='float':v['a']=1.0
   if k=='missing':v.pop('a')
   if k=='extra':v['extra']=0
   if k=='wrong-pin':q['challenge_sha256']='0'*64
   if k=='negative':v['a']=-1
   if k=='large':v['a']=1001
   p.write_text(json.dumps(q));self.runx('submit','strong',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  self.assertFalse(any(r['submitted'] for r in self.runx('status','--head',self.head)['attempts']))
 def test_concurrent_and_tamper(self):
  old=self.head;p=self.paths['strong'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'submit','strong',str(p),'--pin',sha(p.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
