import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,csv,io
from pathlib import Path
P=Path(__file__).with_name('studio.py');F=P.parent/'fixtures'
def sha(b):return hashlib.sha256(b).hexdigest()
class Studio(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite'
        self.paths={p.stem:self.d/p.name for p in F.glob('*.json')}
        for p in F.glob('*.json'):self.paths[p.stem].write_bytes(p.read_bytes())
        self.head=self.initx()['head']
    def tearDown(self):self.t.cleanup()
    def runx(self,*args,fail=False):
        r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
        if fail:self.assertNotIn('Traceback',r.stderr);return
        return json.loads(r.stdout)
    def initx(self,fail=False):
        keys=['plan','suite','inputs'];return self.runx('init',*[self.paths[k] for k in keys],*[v for k in keys for v in ('--'+k+'-pin',sha(self.paths[k].read_bytes()))],fail=fail)
    def record(self,k):
        p=self.paths[k];self.head=self.runx('record',k,p,'--pin',sha(p.read_bytes()),'--head',self.head)['head']
    def compare(self,k):return self.runx('compare',k,'--head',self.head)
    def test_complete_campaign(self):
        out=self.d/'report.zip';self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
        self.record('swap');self.runx('compare','swap','--head',self.head,fail=True)
        self.record('baseline')
        q=self.compare('swap');self.assertEqual((q['gate'],q['new_failures'],q['recovered'],q['reasons']),('hold',1,1,['new-failure-limit']))
        self.assertEqual({x['id']:x['state'] for x in q['rows']},{'one':'new-failure','two':'recovered','three':'still-pass','four':'still-pass'})
        self.record('better');q=self.compare('better');self.assertEqual(q['gate'],'pass');self.assertEqual(q['groups']['b']['delta_mae'],'0.25')
        self.runx('export',out,'--head',self.head,fail=True);self.assertFalse(out.exists())
        self.record('drift');q=self.compare('drift');self.assertEqual(q['reasons'],['group-mae-limit:b']);self.assertEqual(q['groups']['b']['delta_mae'],'0.5')
        stat=self.runx('status','--head',self.head)['runs'];self.assertEqual([r['status'] for r in stat],['pass']*4);self.assertEqual([r['comparison'] for r in stat],[None,'hold','pass','hold'])
        self.runx('export',out,'--head',self.head);original=out.read_bytes();self.runx('verify',out,'--head',self.head)
        with zipfile.ZipFile(out) as z:
            self.assertEqual(set(z.namelist()),{'comparisons.csv','review.html','receipt.json','SHA256SUMS'})
            self.assertEqual(len(list(csv.DictReader(io.StringIO(z.read('comparisons.csv').decode())))),12)
            for line in z.read('SHA256SUMS').decode().splitlines():
                h,k=line.split('  ');self.assertEqual(h,sha(z.read(k)))
        self.runx('export',out,'--head',self.head,fail=True);self.assertEqual(out.read_bytes(),original)
        q=self.d/'replay.zip';self.runx('export',q,'--head',self.head);self.assertEqual(q.read_bytes(),original);q.write_bytes(original+b'x');self.runx('verify',q,'--head',self.head,fail=True)
    def test_invalid_inputs(self):
        p=self.paths['baseline'];self.runx('record','baseline',p,'--pin','0'*64,'--head',self.head,fail=True)
        old=p.read_bytes()
        for kind in ('missing','duplicate','bool','input','nonfinite'):
            x=json.loads(old)
            if kind=='missing':x['records'].pop()
            if kind=='duplicate':x['records'][1]['id']=x['records'][0]['id']
            if kind=='bool':x['records'][0]['prediction']=True
            if kind=='input':x['input_sha256']='0'*64
            if kind=='nonfinite':x['records'][0]['prediction']=float('nan')
            p.write_text(json.dumps(x));self.runx('record','baseline',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
        with sqlite3.connect(self.db) as c:self.assertEqual(c.execute('select count(*) from events').fetchone()[0],1)
        p.write_bytes(old);self.record('baseline')
    def test_bad_plan_and_anchors(self):
        self.db=self.d/'bad.sqlite';p=self.paths['plan'];old=p.read_bytes()
        for k in ('bool','dupe','anchor','missing-group'):
            x=json.loads(old)
            if k=='bool':x['max_new_failures']=True
            if k=='dupe':x['candidates']=['swap','swap']
            if k=='anchor':x['suite_sha256']='0'*64
            if k=='missing-group':x['max_group_mae_increase'].pop('a')
            p.write_text(json.dumps(x));self.initx(fail=True);self.assertFalse(self.db.exists())
    def test_tamper(self):
        self.record('baseline');self.record('better')
        with sqlite3.connect(self.db) as c:c.execute('delete from events where seq=3')
        self.runx('status','--head',self.head,fail=True)
        with sqlite3.connect(self.db) as c:c.execute("update events set body=x'7b7d' where seq=2")
        self.runx('status','--head',self.head,fail=True)
    def test_duplicate_stale_concurrent(self):
        p=self.paths['baseline'];old=self.head;args=[sys.executable,'-B',str(P),'--db',str(self.db),'record','baseline',str(p),'--pin',sha(p.read_bytes()),'--head',old]
        a=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE);b=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        x=a.communicate();y=b.communicate();self.assertEqual(sorted([a.returncode,b.returncode]),[0,2])
        self.head=json.loads(x[0] if a.returncode==0 else y[0])['head'];self.runx('status','--head',old,fail=True)
        self.runx('record','baseline',p,'--pin',sha(p.read_bytes()),'--head',self.head,fail=True)
    def test_absolute_failure_and_baseline_hold(self):
        p=self.paths['baseline'];x=json.loads(p.read_bytes());x['records'][0]['prediction']=99;p.write_text(json.dumps(x));self.record('baseline')
        self.record('better');self.assertIn('baseline-not-passing',self.compare('better')['reasons'])
        p=self.paths['swap'];x=json.loads(p.read_bytes());x['records'][0]['prediction']=105;p.write_text(json.dumps(x));self.record('swap');self.assertIn('candidate-suite-failed',self.compare('swap')['reasons'])
if __name__=='__main__':unittest.main()
