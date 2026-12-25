import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,itertools
from pathlib import Path
import workbench as w
P=Path(__file__).with_name('workbench.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Workbench(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={p.stem:self.d/p.name for p in F.glob('*')}
  for p in F.glob('*'):self.paths[p.stem].write_bytes(p.read_bytes())
  p=self.paths['source-v1'];self.head=self.runx('init',p,'--pin',sha(p.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def submit(self,cmd,k):
  p=self.paths[k];q=self.runx(cmd,p,'--pin',sha(p.read_bytes()),'--head',self.head);self.head=q['head'];return q.get('draft_sha256')
 def review(self,p,decision):self.head=self.runx('review',decision,'--draft-pin',p,'--head',self.head)['head']
 def status(self):return self.runx('status','--head',self.head)
 def test_workflow(self):
  q=self.runx('catalogue','--head',self.head);self.assertTrue(all('text' not in r for r in q['sections']))
  old=self.submit('draft','held');self.assertEqual(self.status()['draft']['findings'][0]['reason'],'required-budget')
  self.runx('review','ready','--draft-pin',old,'--head',self.head,fail=True);self.review(old,'hold')
  out=self.d/'result.zip';self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
  new=self.submit('draft','ready');q=self.status()['draft'];self.assertEqual(q['evidence_bytes'],q['budget_bytes']);self.assertEqual([r['section'] for r in q['selected']],['first','hint','last'])
  self.assertEqual([r['reason'] for r in q['omitted']],['optional-budget','optional-missing'])
  self.runx('review','ready','--draft-pin',old,'--head',self.head,fail=True);self.review(new,'ready')
  self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'evidence.json','reader.html','receipt.json','SHA256SUMS'})
   x=json.loads(z.read('evidence.json'));self.assertEqual([r['text'] for r in x],['Fold one fictional paper square.','Align the edges. <b>Inert text.</b>','Draw one mark; keep the card.'])
   self.assertEqual(len(z.read('evidence.json')),q['budget_bytes'])
   self.assertIn(b'&lt;b&gt;',z.read('reader.html'));self.assertNotIn(b'UNSELECTED-LONG-SENTINEL',b''.join(z.read(k) for k in z.namelist()))
   source=json.loads(self.paths['source-v1'].read_bytes())
   for r in x:
    d=next(y for y in source['documents'] if y['id']==r['document']);s=next(y for y in d['sections'] if y['id']==r['section'])
    independent=lambda a:hashlib.sha256((json.dumps(a,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()).hexdigest()
    self.assertEqual(r['citation'],{'document_sha256':independent(d),'section_sha256':independent(s)})
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  same=self.d/'same.zip';self.runx('export',same,'--head',self.head);self.assertEqual(same.read_bytes(),raw);same.write_bytes(raw+b'x');self.runx('verify',same,'--head',self.head,fail=True)
  self.runx('export',out,'--head',self.head,fail=True)
  self.submit('import','source-v2');self.assertIsNone(self.status()['draft']);self.assertIsNone(self.status()['review'])
  q=self.runx('compare','--head',self.head);self.assertEqual({(r['document'],r['section']):r['state'] for r in q['sections']},{('cards','hint'):'citation-changed',('cards','last'):'changed',('paper','extra'):'unchanged',('paper','first'):'unchanged'})
  p=self.paths['ready'];self.runx('draft',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True);self.runx('verify',out,'--head',self.head,fail=True)
  v=self.submit('draft','ready-v2');self.review(v,'ready')
 def test_literal_budget_reference(self):
  b=self.paths['source-v1'].read_bytes();p=json.loads(self.paths['ready'].read_bytes());rec=w.source(b)
  # Independent direct JSON formatting oracle over selected known references and optional order.
  fmt=lambda a:(json.dumps(a,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
  req=[('paper','first'),('cards','last')];opt=[('paper','extra'),('cards','hint')];order=[opt[0],req[0],opt[1],req[1]]
  for limit in [4,len(fmt([rec[k] for k in req]))-1,len(fmt([rec[k] for k in req])),p['budget_bytes']-1,p['budget_bytes'],len(fmt([rec[k] for k in order])),2000000]:
   q=dict(p,budget_bytes=limit);out=w.plan(b,w.enc(q));chosen=set(req)
   if len(fmt([rec[k] for k in req]))>limit:self.assertFalse(out['complete']);self.assertEqual(out['selected'],[]);continue
   for k in opt:
    v=chosen|{k}
    if len(fmt([rec[x] for x in order if x in v]))<=limit:chosen.add(k)
   expected=[rec[k] for k in order if k in chosen];self.assertEqual(out['selected'],expected);self.assertEqual(out['evidence_bytes'],len(fmt(expected)))
 def test_invalid(self):
  p=self.paths['ready'];raw=p.read_bytes()
  for k in ('duplicate','bool','source','extra'):
   q=json.loads(raw)
   if k=='duplicate':q['requests'].append(q['requests'][0])
   if k=='bool':q['budget_bytes']=True
   if k=='source':q['source_sha256']='0'*64
   if k=='extra':q['requests'][0]['text']='unknown'
   p.write_text(json.dumps(q));self.runx('draft',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  q=json.loads(raw);q['requests'][-1]['required']=True;p.write_text(json.dumps(q));d=self.submit('draft','ready')
  self.assertEqual(self.status()['draft']['findings'][0]['reason'],'required-missing');self.runx('review','ready','--draft-pin',d,'--head',self.head,fail=True)
 def test_concurrent_and_tamper(self):
  old=self.head;p=self.paths['ready'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'draft',str(p),'--pin',sha(p.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
