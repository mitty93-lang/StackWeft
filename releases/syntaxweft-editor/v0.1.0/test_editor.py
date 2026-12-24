import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,itertools
from pathlib import Path
import editor as e
P=Path(__file__).with_name('editor.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Editor(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={x.stem:self.d/x.name for x in F.glob('*')}
  for x in F.glob('*'):self.paths[x.stem].write_bytes(x.read_bytes())
  src=self.paths['fictional'];self.head=self.runx('init',src,'--pin',sha(src.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def draft(self,k):
  x=self.paths[k];q=self.runx('draft',x,'--pin',sha(x.read_bytes()),'--head',self.head);self.head=q['head'];return q['draft_sha256']
 def status(self):return self.runx('status','--head',self.head)
 def review(self,pin,decision):self.head=self.runx('review',decision,'--draft-pin',pin,'--head',self.head)['head']
 def test_workflow(self):
  x=self.status();self.assertEqual([(r['line'],r['code']) for r in x['source_audit']['issues']],[(2,'root_relation_mismatch'),(3,'unknown_upos'),(7,'missing_head')])
  loc=self.runx('locate','7','--head',self.head);self.assertEqual((loc['token_id'],loc['form'],loc['fields']['HEAD']),('1','Cards','9'))
  self.runx('locate','1','--head',self.head,fail=True)
  old=self.draft('partial');self.assertEqual(self.status()['draft']['candidate_audit']['issues'],[{'line':7,'code':'missing_head'}])
  self.runx('review','ready','--draft-pin',old,'--head',self.head,fail=True);self.review(old,'hold')
  out=self.d/'edition.zip';self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
  new=self.draft('complete');self.assertIsNone(self.status()['review']);self.assertEqual(self.status()['draft']['candidate_audit']['issues'],[])
  self.assertEqual(self.runx('compare','--head',self.head)['changes'],[{'line':7,'field':'HEAD','previous':None,'current':{'line':7,'token_id':'1','field':'HEAD','before':'9','after':'2'},'change':'added'}])
  self.runx('review','ready','--draft-pin',old,'--head',self.head,fail=True);self.runx('export',out,'--head',self.head,fail=True);self.review(new,'ready')
  self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  src=self.paths['fictional'].read_bytes();expected=src.replace(b'2\troot\t_\t_\n2\tfolds',b'2\tnsubj\t_\t_\n2\tfolds').replace(b'\tWRONG\t',b'\tVERB\t').replace(b'\t9\tnsubj\t',b'\t2\tnsubj\t')
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'corrected.conllu','receipt.json','review.html','SHA256SUMS'})
   self.assertEqual(z.read('corrected.conllu'),expected)
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  self.assertEqual(self.paths['fictional'].read_bytes(),src)
  q=self.d/'rebuild.zip';self.runx('export',q,'--head',self.head);self.assertEqual(q.read_bytes(),raw)
  self.runx('export',out,'--head',self.head,fail=True);q.write_bytes(raw+b'x');self.runx('verify',q,'--head',self.head,fail=True)
  self.draft('partial');self.assertIsNone(self.status()['review']);self.runx('verify',out,'--head',self.head,fail=True)
 def test_reference_subsets(self):
  b=self.paths['fictional'].read_bytes();p=json.loads(self.paths['complete'].read_bytes());changes=p['changes']
  # Independent exact-byte replacement and known issue count for each nonempty subset.
  edits=[(2,7,'nsubj'),(3,3,'VERB'),(7,6,'2')];n=0
  for size in range(1,4):
   for indices in itertools.combinations(range(3),size):
    lines=b.decode().split('\n')
    for i in indices:
     line,col,value=edits[i];r=lines[line-1].split('\t');r[col]=value;lines[line-1]='\t'.join(r)
    x=dict(p,changes=[changes[i] for i in indices]);result,_,_,audit=e.patch(b,e.enc(x))
    self.assertEqual(result,'\n'.join(lines).encode());self.assertEqual(len(audit['issues']),3-size);n+=1
  self.assertEqual(n,7)
 def test_invalid(self):
  p=self.paths['complete'];raw=p.read_bytes()
  for k in ('wrong-source','wrong-token','wrong-before','duplicate','form-edit','bool-line','invalid-tag','invalid-head','no-op'):
   q=json.loads(raw);r=q['changes'][0]
   if k=='wrong-source':q['source_sha256']='0'*64
   if k=='wrong-token':r['token_id']='2'
   if k=='wrong-before':r['before']='nsubj'
   if k=='duplicate':q['changes'].append(r.copy())
   if k=='form-edit':r['field']='FORM'
   if k=='bool-line':r['line']=True
   if k=='invalid-tag':q['changes'][1]['after']='MADEUP'
   if k=='invalid-head':q['changes'][2]['after']='-1'
   if k=='no-op':r['after']=r['before']
   p.write_text(json.dumps(q));self.runx('draft',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  self.assertIsNone(self.status()['draft'])
 def test_native_cycle_hold(self):
  p=self.paths['complete'];q=json.loads(p.read_bytes());q['changes'][2]['after']='1';p.write_text(json.dumps(q));d=self.draft('complete')
  self.assertIn('dependency_cycle',[r['code'] for r in self.status()['draft']['candidate_audit']['issues']])
  self.runx('review','ready','--draft-pin',d,'--head',self.head,fail=True)
 def test_competing_and_tamper(self):
  old=self.head;x=self.paths['complete'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'draft',str(x),'--pin',sha(x.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
if __name__=='__main__':unittest.main()
