import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,itertools
from pathlib import Path
import planner as p
P=Path(__file__).with_name('planner.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Planner(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={x.stem:self.d/x.name for x in F.glob('*.json')}
  for x in F.glob('*.json'):self.paths[x.stem].write_bytes(x.read_bytes())
  src=self.paths['curriculum'];self.head=self.runx('init',src,'--pin',sha(src.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def draft(self,key):
  x=self.paths[key];q=self.runx('draft',x,'--pin',sha(x.read_bytes()),'--head',self.head);self.head=q['head'];return q['plan_sha256']
 def status(self):return self.runx('status','--head',self.head)
 def review(self,choice,pin):
  self.head=self.runx('review',choice,'--plan-pin',pin,'--head',self.head)['head']
 def test_workflow(self):
  cat=self.runx('catalogue','--head',self.head)
  self.assertTrue(all('answer' not in x and 'facilitator_note' not in x for x in cat['activities']))
  old=self.draft('draft-held');self.assertFalse(self.status()['assessment']['complete'])
  self.assertEqual([x['kind'] for x in self.status()['assessment']['findings']],['prerequisite-not-earlier','prerequisite-not-earlier','required-objectives-missing'])
  self.runx('review','ready','--plan-pin',old,'--head',self.head,fail=True);self.review('hold',old)
  out=self.d/'learner.zip';self.runx('export','learner',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
  new=self.draft('draft-ready');self.assertIsNone(self.status()['review']);self.assertTrue(self.status()['assessment']['complete'])
  self.assertEqual(self.status()['assessment']['total_minutes'],30)
  self.runx('review','ready','--plan-pin',old,'--head',self.head,fail=True)
  q=self.runx('compare','--head',self.head);self.assertEqual(q['added'],['pattern-card']);self.assertEqual(q['removed'],['extend-card'])
  self.runx('export','learner',out,'--head',self.head,fail=True);self.review('ready',new)
  teacher=self.d/'teacher.zip'
  self.runx('export','learner',out,'--head',self.head);self.runx('export','teacher',teacher,'--head',self.head)
  self.runx('verify','learner',out,'--head',self.head);self.runx('verify','teacher',teacher,'--head',self.head)
  self.runx('verify','teacher',out,'--head',self.head,fail=True)
  for kind,zpath in [('learner',out),('teacher',teacher)]:
   with zipfile.ZipFile(zpath) as z:
    self.assertEqual(set(z.namelist()),{kind+'.json',kind+'.html','SHA256SUMS'})
    obj=json.loads(z.read(kind+'.json'));self.assertEqual(obj['edition'],kind);self.assertEqual(obj['total_minutes'],30);self.assertEqual([a['id'] for a in obj['activities']],['shape-card','count-card','pattern-card'])
    html=z.read(kind+'.html')
    for a in obj['activities']:self.assertEqual('answer' in a,kind=='teacher');self.assertEqual('facilitator_note' in a,kind=='teacher')
    self.assertEqual(b'private red key' in html,kind=='teacher')
    for line in z.read('SHA256SUMS').decode().splitlines():
     h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  self.assertNotIn(b'Circle.',zipfile.ZipFile(out).read('learner.json'))
  raw=out.read_bytes();q=self.d/'same.zip';self.runx('export','learner',q,'--head',self.head);self.assertEqual(q.read_bytes(),raw)
  self.runx('export','learner',out,'--head',self.head,fail=True);self.assertEqual(out.read_bytes(),raw)
  q.write_bytes(raw+b'x');self.runx('verify','learner',q,'--head',self.head,fail=True)
  rev=self.draft('draft-revise');self.assertEqual(self.status()['assessment']['total_minutes'],26);self.assertIsNone(self.status()['review'])
  self.runx('verify','learner',out,'--head',self.head,fail=True)
 def test_independent_plans(self):
  src,goals,acts=p.source(self.paths['curriculum'].read_bytes());n=0
  # Independent enumerator over every nonempty permutation of five known cards.
  for size in range(1,6):
   for xs in itertools.permutations(acts,size):
    first={};mins=sum(acts[k]['minutes'] for k in xs)
    for i,k in enumerate(xs):first.setdefault(acts[k]['objective'],i)
    expected=(mins<=30 and {'shape','count','pattern'}<=set(first) and all(dep in first and first[dep]<i for i,k in enumerate(xs) for dep in goals[acts[k]['objective']]['requires']))
    self.assertEqual(p.evaluate(goals,acts,30,list(xs))['complete'],expected);n+=1
  self.assertEqual(n,325)
 def test_invalid_source_and_draft(self):
  x=self.paths['draft-held'];old=x.read_bytes()
  for q in ([],['shape-card','shape-card'],['missing'],[True]):
   x.write_text(json.dumps(q));self.runx('draft',x,'--pin',sha(x.read_bytes()),'--head',self.head,fail=True)
  x.write_bytes(old);self.runx('draft',x,'--pin','0'*64,'--head',self.head,fail=True)
  self.db=self.d/'new.sqlite';src=self.paths['curriculum'];old=src.read_bytes()
  for kind in ('cycle','bool','extra','action'):
   q=json.loads(old)
   if kind=='cycle':q['objectives'][0]['requires']=['count']
   if kind=='bool':q['activities'][0]['minutes']=True
   if kind=='extra':q['objectives'][0]['student']='someone'
   if kind=='action':q['activities'][0]['action']='new action'
   src.write_text(json.dumps(q));self.runx('init',src,'--pin',sha(src.read_bytes()),fail=True);self.assertFalse(self.db.exists())
 def test_tamper_and_concurrent(self):
  old=self.head;x=self.paths['draft-ready'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'draft',str(x),'--pin',sha(x.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
