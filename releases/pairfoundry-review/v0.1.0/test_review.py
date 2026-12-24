import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile
from pathlib import Path
P=Path(__file__).with_name('review.py')
F=Path(__file__).parent/'fixtures/fictional.json'
def sha(b):return hashlib.sha256(b).hexdigest()
class Review(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'review.sqlite';self.source=self.d/'data.json';self.source.write_bytes(F.read_bytes());self.head=self.runx('init',self.source,'--pin',sha(self.source.read_bytes()))['head']
    def tearDown(self):self.t.cleanup()
    def runx(self,*args,fail=False):
        r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
        if fail:self.assertNotIn('Traceback',r.stderr);return
        return json.loads(r.stdout)
    def panel(self,slot):return self.runx('next','--slot',slot,'--head',self.head)['panel']
    def vote(self,p,v):
        self.head=self.runx('vote',p['case'],'--slot',p['slot'],'--panel',p['panel_sha256'],'--choice',v,'--head',self.head)['head']
    def choose(self,p,answer):self.vote(p,'left' if p['left']==answer else 'right')
    def states(self):return self.runx('status','--head',self.head)['cases']
    def test_workflow(self):
        out=self.d/'result.zip';self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
        expected={'a':'A circle.','b':'A triangle.','d':'The letter B.'}
        order={}
        for slot in ('one','two'):
            for i in range(5):
                p=self.panel(slot);k=p['case'];self.assertNotIn('a',p);self.assertNotIn('b',p)
                if slot=='one':order[k]=(p['left'],p['right'])
                else:self.assertEqual(order[k],(p['right'],p['left']))
                if k=='c':self.vote(p,'tie')
                elif k=='e':self.vote(p,'skip')
                elif k=='b' and slot=='two':self.choose(p,'A rectangle.')
                else:self.choose(p,expected[k])
        self.assertIsNone(self.panel('one'));self.assertIsNone(self.panel('two'))
        self.assertEqual([r['state'] for r in self.states()],['consensus','disagreement','omitted','consensus','omitted'])
        self.runx('export',out,'--head',self.head,fail=True);p=self.panel('resolve');self.assertEqual(p['case'],'b');self.choose(p,expected['b']);self.assertIsNone(self.panel('resolve'))
        self.assertEqual([r['state'] for r in self.states()],['consensus','adjudicated','omitted','consensus','omitted'])
        q=self.runx('export',out,'--head',self.head)
        self.runx('verify',out,'--head',self.head)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(set(z.namelist()),{'fit.jsonl','test.jsonl','receipt.json','review.html','SHA256SUMS'})
            f=[json.loads(x) for x in z.read('fit.jsonl').splitlines()];t=[json.loads(x) for x in z.read('test.jsonl').splitlines()]
            self.assertEqual([(x['id'],x['preferred'],x['basis']) for x in f],[('a',expected['a'],'consensus'),('b',expected['b'],'adjudicated')])
            self.assertEqual([(x['id'],x['preferred']) for x in t],[('d',expected['d'])])
            self.assertFalse({x['family'] for x in f}&{x['family'] for x in t})
            receipt=json.loads(z.read('receipt.json'));self.assertEqual(receipt['counts'],{'fit':2,'test':1});self.assertEqual(receipt['omitted'],2)
            for line in z.read('SHA256SUMS').decode().splitlines():
                d,k=line.split('  ');self.assertEqual(d,sha(z.read(k)))
        self.assertEqual(q['sha256'],sha(out.read_bytes()));orig=out.read_bytes()
        self.runx('export',out,'--head',self.head,fail=True);self.assertEqual(out.read_bytes(),orig)
        other=self.d/'rebuild.zip';self.runx('export',other,'--head',self.head);self.assertEqual(other.read_bytes(),orig);other.write_bytes(orig+b'junk');self.runx('verify',other,'--head',self.head,fail=True)
    def test_scope_and_stale(self):
        p=self.panel('one');old=self.head
        self.runx('vote',p['case'],'--slot','two','--panel',p['panel_sha256'],'--choice','left','--head',old,fail=True)
        self.runx('vote',p['case'],'--slot','resolve','--panel',p['panel_sha256'],'--choice','left','--head',old,fail=True)
        self.vote(p,'left')
        self.runx('vote',p['case'],'--slot','one','--panel',p['panel_sha256'],'--choice','right','--head',self.head,fail=True)
        self.runx('status','--head',old,fail=True)
        self.assertEqual(self.panel('one')['case'],'b')
    def test_tamper(self):
        p=self.panel('one');self.vote(p,'left')
        with sqlite3.connect(self.db) as c:c.execute('DELETE FROM events WHERE seq=2')
        self.runx('status','--head',self.head,fail=True)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE events SET body=x'7b7d'")
        self.runx('status','--head',self.head,fail=True)
    def test_input_controls(self):
        src=json.loads(F.read_bytes());self.db=self.d/'new.sqlite'
        for mutate in ('dupe','family','same','extra'):
            x=json.loads(F.read_bytes())
            if mutate=='dupe':x['cases'].append(dict(x['cases'][0],id='new',a=x['cases'][0]['b'],b=x['cases'][0]['a']))
            if mutate=='family':x['cases'].append(dict(x['cases'][0],id='new',family='other',a='Another choice.'))
            if mutate=='same':x['cases'][0]['b']=x['cases'][0]['a'].upper()
            if mutate=='extra':x['cases'][0]['reviewer']='someone'
            self.source.write_text(json.dumps(x));self.runx('init',self.source,'--pin',sha(self.source.read_bytes()),fail=True);self.assertFalse(self.db.exists())
        self.source.write_bytes(F.read_bytes());self.runx('init',self.source,'--pin','0'*64,fail=True)
        self.source.write_text('{"schema":"pairfoundry.review.v1","cases":[],"cases":[]}');self.runx('init',self.source,'--pin',sha(self.source.read_bytes()),fail=True)
    def test_slot_concurrency(self):
        p=self.panel('one');args=[sys.executable,'-B',str(P),'--db',str(self.db),'vote',p['case'],'--slot','one','--panel',p['panel_sha256'],'--choice','left','--head',self.head]
        a=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        x=a.communicate();y=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2])
        self.head=json.loads(x[0] if a.returncode==0 else y[0])['head'];self.assertEqual(self.panel('one')['case'],'b')
if __name__=='__main__':unittest.main()
