import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,xml.etree.ElementTree as ET,csv,io,itertools
from pathlib import Path
import graphdesk as g
P=Path(__file__).with_name('graphdesk.py');F=P.parent/'fixtures/fictional.json'
def sha(b):return hashlib.sha256(b).hexdigest()
class GraphDesk(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.f=self.d/'source.json';self.f.write_bytes(F.read_bytes());self.head=self.runx('init',self.f,'--pin',sha(self.f.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def proposal(self,i,a,k,b):
  q=self.runx('propose',i,a,k,b,'fixture-note','--head',self.head);self.head=q['head'];return q['proposal_sha256']
 def decide(self,i,action,p):
  self.head=self.runx('decide',i,action,'--proposal-pin',p,'--head',self.head)['head']
 def path(self,a,b,*args):return self.runx('path',a,b,*args,'--head',self.head)
 def test_complete_workflow(self):
  self.assertEqual([r['id'] for r in self.runx('find','paper exhibit','--head',self.head)['matches']],['color','fold','card','collection','craft'])
  self.assertEqual([x['id'] for x in self.path('collection','art')['edges']],['e-one','e-three','e-four'])
  self.assertFalse(self.path('collection','art','--max-hops','2')['reachable'])
  self.assertFalse(self.path('art','collection')['reachable'])
  self.assertFalse(self.path('color','craft')['reachable'])
  p=self.proposal('pending','color','tagged','craft');self.assertFalse(self.path('color','craft')['reachable'])
  self.runx('decide','pending','accept','--proposal-pin','0'*64,'--head',self.head,fail=True)
  self.decide('pending','accept',p);self.assertEqual(self.path('color','craft')['hops'],1)
  q=self.proposal('reject','fold','tagged','study');self.decide('reject','reject',q);self.assertFalse(self.path('fold','study')['reachable'])
  r=self.proposal('cycle','art','broader','craft');self.runx('decide','cycle','accept','--proposal-pin',r,'--head',self.head,fail=True)
  self.decide('cycle','reject',r)
  out=self.d/'graph.zip';self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'graph.json','graph.graphml','edges.csv','review.html','SHA256SUMS'})
   doc=json.loads(z.read('graph.json'));self.assertEqual(len(doc['edges']),7);self.assertEqual([x['state'] for x in doc['proposal_states']],['rejected','accepted','rejected'])
   ns={'x':'http://graphml.graphdrawing.org/xmlns'};root=ET.fromstring(z.read('graph.graphml'));self.assertEqual(len(root.findall('.//x:node',ns)),7);self.assertEqual(len(root.findall('.//x:edge',ns)),7)
   rows=list(csv.DictReader(io.StringIO(z.read('edges.csv').decode())));self.assertEqual(len(rows),7)
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  self.runx('export',out,'--head',self.head,fail=True);self.assertEqual(out.read_bytes(),raw)
  q=self.d/'copy.zip';self.runx('export',q,'--head',self.head);self.assertEqual(q.read_bytes(),raw);q.write_bytes(raw+b'x');self.runx('verify',q,'--head',self.head,fail=True)
  self.decide('pending','withdraw',p);self.assertFalse(self.path('color','craft')['reachable'])
  self.runx('verify',out,'--head',self.head,fail=True)
 def test_reference_paths(self):
  with sqlite3.connect(self.db) as c:_,nodes,base,props,_=g.replay(c)
  # Independently enumerate simple directed paths, not the implementation queue.
  graph=list(base.values());checks=0
  for a,z in itertools.product(nodes,repeat=2):
   for rels in [['contains','tagged','related','broader'],['tagged','broader'],['related']]:
    for cap in range(5):
     def walk(n,seen,depth):
      if n==z:return [depth]
      if depth==cap:return []
      return [k for e in graph if e['source']==n and e['relation'] in rels and e['target'] not in seen for k in walk(e['target'],seen|{e['target']},depth+1)]
     expected=walk(a,{a},0);actual=g.path(nodes,base,a,z,rels,cap)
     self.assertEqual(actual['hops'],min(expected) if expected else None);checks+=1
  self.assertEqual(checks,735)
 def test_edge_inputs(self):
  for i,a,k,b in [('dupe','collection','contains','fold'),('type','fold','contains','color'),('unknown','fold','related','no-such'),('self','fold','related','fold')]:
   self.runx('propose',i,a,k,b,'fixture-note','--head',self.head,fail=True)
  self.runx('decide','e-one','withdraw','--proposal-pin','0'*64,'--head',self.head,fail=True)
  p=self.proposal('new','color','tagged','craft');self.runx('propose','again','color','tagged','craft','fixture-note','--head',self.head,fail=True)
  self.decide('new','reject',p);self.runx('decide','new','accept','--proposal-pin',p,'--head',self.head,fail=True)
 def test_source_fail(self):
  self.db=self.d/'bad.sqlite';x=json.loads(F.read_bytes())
  for variant in ('duplicate-node','cycle','extra'):
   q=json.loads(F.read_bytes())
   if variant=='duplicate-node':q['nodes'].append(q['nodes'][0])
   if variant=='cycle':q['edges'].append({'id':'cycle','source':'art','relation':'broader','target':'craft','evidence':'fixture'})
   if variant=='extra':q['nodes'][0]['owner']='someone'
   self.f.write_text(json.dumps(q));self.runx('init',self.f,'--pin',sha(self.f.read_bytes()),fail=True);self.assertFalse(self.db.exists())
 def test_tamper_and_competing(self):
  old=self.head
  cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'propose','new','color','tagged','craft','fixture-note','--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  x=a.communicate();y=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(x[0] if a.returncode==0 else y[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
