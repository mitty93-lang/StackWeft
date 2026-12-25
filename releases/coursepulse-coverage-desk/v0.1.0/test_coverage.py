import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,itertools,csv,io
from pathlib import Path
import coverage as c
P=Path(__file__).with_name('coverage.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Desk(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={p.stem:self.d/p.name for p in F.glob('*')}
  for p in F.glob('*'):self.paths[p.stem].write_bytes(p.read_bytes())
  p=self.paths['plan'];self.head=self.runx('init',p,'--pin',sha(p.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def ingest(self,k):
  p=self.paths[k];self.head=self.runx('import',p,'--pin',sha(p.read_bytes()),'--head',self.head)['head']
 def rows(self):return self.runx('status','--head',self.head)['weeks']
 def mark(self,r,state):
  self.head=self.runx('mark',r['course'],r['presentation'],r['week'],'--state',state,'--evidence-pin',r['evidence_sha256'],'--head',self.head)['head']
 def test_workflow(self):
  self.ingest('snapshot-v1');rows=self.rows();self.assertEqual([x['complete_total'] for x in rows],[0,None,28,None]);self.assertEqual([x['missing_days'] for x in rows],[[],list(range(7,14)),[],[10]])
  out=self.d/'report.zip';self.runx('export',out,'--head',self.head,fail=True)
  bad=rows[1];self.runx('mark',bad['course'],bad['presentation'],bad['week'],'--state','checked','--evidence-pin',bad['evidence_sha256'],'--head',self.head,fail=True)
  for x in rows:self.mark(x,'checked' if x['status']=='complete' else 'deferred')
  self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'weeks.csv','evidence.json','review.html','SHA256SUMS'})
   csvrows=list(csv.DictReader(io.StringIO(z.read('weeks.csv').decode())));self.assertEqual([x['complete_total'] for x in csvrows],['0','','28',''])
   self.assertEqual([x['mark'] for x in csvrows],['checked','deferred','checked','deferred'])
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  same=self.d/'same.zip';self.runx('export',same,'--head',self.head);self.assertEqual(same.read_bytes(),raw);same.write_bytes(raw+b'x');self.runx('verify',same,'--head',self.head,fail=True)
  self.runx('export',out,'--head',self.head,fail=True)
  self.ingest('snapshot-v2');q=self.rows();self.assertEqual([x['complete_total'] for x in q],[None,None,33,2]);self.assertEqual([x['mark'] for x in q],['unmarked']*4)
  d=self.runx('compare','--head',self.head)['weeks'];self.assertEqual([v['day_changes'] for v in d],[[{'day':6,'before':0,'after':None,'state':'missing-now'}],[],[{'day':3,'before':4,'after':9,'state':'changed'}],[{'day':10,'before':None,'after':2,'state':'arrived'}]])
  old=rows[0];self.runx('mark',old['course'],old['presentation'],old['week'],'--state','deferred','--evidence-pin',old['evidence_sha256'],'--head',self.head,fail=True)
  self.runx('verify',out,'--head',self.head,fail=True)
 def test_reference_all_presence(self):
  # Every one-week subset, observed zero included.
  g={('paper','p1'):1}
  for mask in range(128):
   vals={j:j for j in range(7) if mask&(1<<j)};data={('paper','p1'):vals} if vals else {}
   row=c.weeks(data,g,'0'*64,{})[0];missing=[j for j in range(7) if j not in vals]
   self.assertEqual(row['missing_days'],missing);self.assertEqual(row['complete_total'],None if missing else sum(vals.values()));self.assertEqual([d['count'] for d in row['days']],[vals.get(j) for j in range(7)])
 def test_bad_source(self):
  p=self.paths['snapshot-v1'];raw=p.read_bytes()
  v=[b'course,presentation,day,clicks,student\npaper,p1,0,1,x\n',b'course,presentation,day,clicks\npaper,p1,0,"unterminated\n',b'course,presentation,day,clicks\npaper,p1,0,1\npaper,p1,0,2\n',b'course,presentation,day,clicks\npaper,p1,14,1\n',b'course,presentation,day,clicks\nunknown,p1,0,1\n',b'course,presentation,day,clicks\npaper,p1,0,-1\n']
  for b in v:p.write_bytes(b);self.runx('import',p,'--pin',sha(b),'--head',self.head,fail=True)
  p.write_bytes(raw);self.runx('import',p,'--pin','0'*64,'--head',self.head,fail=True)
 def test_concurrent_and_tamper(self):
  old=self.head;p=self.paths['snapshot-v1'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'import',str(p),'--pin',sha(p.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
