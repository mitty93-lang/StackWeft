import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,posixpath
from html.parser import HTMLParser
from pathlib import Path
import docstudio as d
P=Path(__file__).with_name('docstudio.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class H(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.tags=[]
 def handle_starttag(self,t,a):
  self.tags.append(t);self.links.extend(v for k,v in a if k=='href')
class Doc(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.paths={x.stem:self.d/x.name for x in F.glob('*')}
  for x in F.glob('*'):self.paths[x.stem].write_bytes(x.read_bytes())
  p=self.paths['source-v1'];self.head=self.runx('init',p,'--pin',sha(p.read_bytes()))['head']
 def tearDown(self):self.t.cleanup()
 def runx(self,*args,fail=False):
  r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
  self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
  if fail:self.assertNotIn('Traceback',r.stderr);return
  return json.loads(r.stdout)
 def submit(self,cmd,k):
  p=self.paths[k];q=self.runx(cmd,p,'--pin',sha(p.read_bytes()),'--head',self.head);self.head=q['head'];return q.get('draft_sha256')
 def review(self,p,decision):self.head=self.runx('review',decision,'--layout-pin',p,'--head',self.head)['head']
 def status(self):return self.runx('status','--head',self.head)
 def check_links(self,z):
  count=0
  for n in z.namelist():
   if not n.endswith('.html'):continue
   x=H();x.feed(z.read(n).decode());self.assertNotIn('script',x.tags);self.assertNotIn('iframe',x.tags)
   for a in x.links:
    self.assertNotIn(':',a);self.assertIn(posixpath.normpath(posixpath.join(posixpath.dirname(n),a)),z.namelist());count+=1
  return count
 def test_workflow(self):
  q=self.runx('find','paper folding','--head',self.head);self.assertEqual([r['id'] for r in q['matches']],['example','intro','tips'])
  old=self.submit('layout','layout-held');self.assertEqual(self.status()['layout']['findings'],[{'kind':'link-target-not-selected','page':'example','target':'tips','target_state':'excluded'}])
  self.runx('review','ready','--layout-pin',old,'--head',self.head,fail=True);self.review(old,'hold')
  out=self.d/'site.zip';self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
  ready=self.submit('layout','layout-ready');self.assertTrue(self.status()['layout']['complete']);self.assertIsNone(self.status()['review'])
  self.runx('review','ready','--layout-pin',old,'--head',self.head,fail=True);self.review(ready,'ready')
  self.runx('export',out,'--head',self.head);self.runx('verify',out,'--head',self.head);raw=out.read_bytes()
  with zipfile.ZipFile(out) as z:
   self.assertEqual(set(z.namelist()),{'index.html','pages/intro.html','pages/example.html','pages/tips.html','receipt.json','search-index.json','SHA256SUMS'})
   self.assertEqual(self.check_links(z),9)
   self.assertIn(b'&lt;script&gt;',z.read('pages/example.html'))
   self.assertNotIn(b'EXCLUDED-BODY-SENTINEL',b''.join(z.read(k) for k in z.namelist()))
   for line in z.read('SHA256SUMS').decode().splitlines():
    h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
  same=self.d/'rebuild.zip';self.runx('export',same,'--head',self.head);self.assertEqual(same.read_bytes(),raw)
  self.runx('export',out,'--head',self.head,fail=True);same.write_bytes(raw+b'x');self.runx('verify',same,'--head',self.head,fail=True)
  self.submit('import','source-v2');self.assertIsNone(self.status()['layout']);self.assertIsNone(self.status()['review'])
  q=self.runx('compare','--head',self.head);self.assertEqual({r['id']:r['state'] for r in q['pages']},{'appendix':'added','draft':'removed','example':'changed','intro':'unchanged','tips':'unchanged'})
  self.runx('verify',out,'--head',self.head,fail=True)
  p=self.paths['layout-ready'];self.runx('layout',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  v2=self.submit('layout','layout-v2');self.review(v2,'ready');o=self.d/'second.zip';self.runx('export',o,'--head',self.head)
  with zipfile.ZipFile(o) as z:self.assertEqual(self.check_links(z),12)
 def test_invalid_layout(self):
  p=self.paths['layout-ready'];raw=p.read_bytes()
  for k in ('duplicate','unknown','source','duplicate-section','overlap'):
   x=json.loads(raw)
   if k=='duplicate':x['sections'][1]['pages'].append('intro')
   if k=='unknown':x['sections'][1]['pages'].append('unknown')
   if k=='source':x['source_sha256']='0'*64
   if k=='duplicate-section':x['sections'].append(x['sections'][0])
   if k=='overlap':x['excluded'].append('intro')
   p.write_text(json.dumps(x));self.runx('layout',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
  x=json.loads(raw);x['sections'].pop();p.write_text(json.dumps(x));self.submit('layout','layout-ready')
  self.assertEqual([v['kind'] for v in self.status()['layout']['findings']],['omitted-sections','undecided-pages','link-target-not-selected'])
 def test_bad_source(self):
  p=self.paths['source-v2'];raw=p.read_bytes()
  for k in ('traversal','duplicate','extra','external-link'):
   x=json.loads(raw)
   if k=='traversal':x['pages'][0]['id']='../other'
   if k=='duplicate':x['pages'].append(x['pages'][0])
   if k=='extra':x['pages'][0]['owner']='someone'
   if k=='external-link':x['pages'][0]['links']=['https://example.invalid']
   p.write_text(json.dumps(x));self.runx('import',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
 def test_concurrency_and_tamper(self):
  old=self.head;p=self.paths['layout-ready'];cmd=[sys.executable,'-B',str(P),'--db',str(self.db),'layout',str(p),'--pin',sha(p.read_bytes()),'--head',old]
  a=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
  u=a.communicate();v=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2]);self.head=json.loads(u[0] if a.returncode==0 else v[0])['head']
  self.runx('status','--head',old,fail=True)
  with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=2')
  self.runx('status','--head',self.head,fail=True)
  with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d'")
  self.runx('status','--head',self.head,fail=True)
 def test_independent_link_subsets(self):
  import itertools
  b=self.paths['source-v1'].read_bytes();q=json.loads(b);pages={r['id']:r for r in q['pages']};n=0
  for size in range(1,5):
   for subset in itertools.combinations(pages,size):
    s=set(subset);x={'schema':d.SCHEMA,'source_sha256':sha(b),'sections':[{'section':'start','pages':list(subset)},{'section':'guide','pages':[]}],'excluded':sorted(set(pages)-s)}
    expected=[(k,t) for k in subset for t in pages[k]['links'] if t not in s]
    _,r=d.layout(b,d.enc(x));self.assertEqual(r['complete'],not expected);self.assertEqual([(z['page'],z['target']) for z in r['findings']],expected);n+=1
  self.assertEqual(n,15)
if __name__=='__main__':unittest.main()
