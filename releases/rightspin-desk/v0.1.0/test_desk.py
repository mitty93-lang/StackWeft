import unittest,tempfile,subprocess,sys,json,hashlib,sqlite3,zipfile,csv,io
from pathlib import Path
P=Path(__file__).with_name('desk.py')
Z='0'*64
def record(i,*rights):return {'attributes':{'doi':'10.99999/fiction-'+str(i),'rightsList':list(rights)}}
def dec(i):return {'rightsIdentifier':i}
def write(p,rows):
    p.write_text(json.dumps({'data':rows}));return hashlib.sha256(p.read_bytes()).hexdigest()
class Desk(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.d=Path(self.t.name);self.db=self.d/'test.sqlite';self.a=self.d/'a.json';self.b=self.d/'b.json';self.head=self.runx('init')['head']
        self.x=[record(1,dec('CC0-1.0')),record(2),record(3,dec('MIT'),dec('CC0-1.0')),record(4,{'rightsIdentifier':'MIT','rightsUri':'https://creativecommons.org/licenses/by/4.0/'}),record(5,dec('CC-BY-4.0')),record(6,dec('Unlisted')),record(7,dec('MIT'),{'rights':'unknown text'})]
        self.pin=write(self.a,self.x)
    def tearDown(self):self.t.cleanup()
    def runx(self,*args,fail=False):
        r=subprocess.run([sys.executable,'-B',str(P),'--db',str(self.db),*map(str,args)],capture_output=True,text=True)
        self.assertEqual(r.returncode,2 if fail else 0,r.stderr)
        if fail:self.assertNotIn('Traceback',r.stderr);return r.stderr
        return json.loads(r.stdout)
    def ingest(self,p=None,pin=None,allow='CC0-1.0'):
        self.head=self.runx('import',p or self.a,'--pin',pin or self.pin,'--allow',allow,'--head',self.head)['head']
    def status(self):return self.runx('status','--head',self.head)['rows']
    def test_full_workflow(self):
        self.ingest();r=self.status();self.assertEqual([z['status'] for z in r],['explicit','missing','multiple','conflict','explicit','unrecognized','mixed'])
        self.assertEqual([z['policy'] for z in r],['matches-declared-policy']+['needs-review']*6)
        old=self.head;self.head=self.runx('mark',r[1]['doi'],'--evidence',r[1]['evidence'],'--state','deferred','--head',self.head)['head']
        self.assertEqual(self.status()[1]['mark'],'deferred');self.runx('status','--head',old,fail=True)
        p=self.d/'review.zip';q=self.runx('export',p,'--head',self.head);self.assertEqual(q['sha256'],hashlib.sha256(p.read_bytes()).hexdigest())
        self.runx('verify',p,'--head',self.head)
        with zipfile.ZipFile(p) as z:
            self.assertEqual(set(z.namelist()),{'review.csv','review.html','receipt.json','SHA256SUMS'})
            rows=list(csv.DictReader(io.StringIO(z.read('review.csv').decode())));self.assertEqual(rows,self.status())
            for line in z.read('SHA256SUMS').decode().splitlines():
                digest,path=line.split('  ');self.assertEqual(digest,hashlib.sha256(z.read(path)).hexdigest())
        self.runx('export',p,'--head',self.head,fail=True);self.assertEqual(p.read_bytes()[:2],b'PK')
        q=self.d/'rebuild.zip';self.runx('export',q,'--head',self.head);self.assertEqual(p.read_bytes(),q.read_bytes())
        q.write_bytes(q.read_bytes()+b'x');self.runx('verify',q,'--head',self.head,fail=True)
    def test_revision(self):
        self.ingest();r=self.status();self.head=self.runx('mark',r[0]['doi'],'--evidence',r[0]['evidence'],'--state','checked','--head',self.head)['head']
        p=write(self.b,[record(1,dec('CC-BY-4.0')),record(2),record(5,dec('CC-BY-4.0')),record(8,dec('MIT'))]);self.ingest(self.b,p,'CC-BY-4.0')
        c=self.runx('compare','--head',self.head)['rows']
        self.assertEqual([z['change'] for z in c],['declaration-changed','unchanged','removed','removed','policy-changed','removed','removed','added'])
        self.assertEqual([z['mark'] for z in self.status()],['unmarked']*4)
        self.runx('mark',r[0]['doi'],'--evidence',r[0]['evidence'],'--state','checked','--head',self.head,fail=True)
    def test_inputs(self):
        self.runx('import',self.a,'--pin',Z,'--allow','MIT','--head',self.head,fail=True)
        self.runx('import',self.a,'--pin',self.pin,'--allow','unknown','--head',self.head,fail=True)
        for raw in ('{"data":[],"data":[]}', '{"data":[{"attributes":{"doi":"10.99999/a","rightsList":null}}]}','{"data":[{"attributes":{"doi":"10.99999/a","rightsList":[],"creators":[]}}]}'):
            self.a.write_text(raw);self.runx('import',self.a,'--pin',hashlib.sha256(self.a.read_bytes()).hexdigest(),'--allow','MIT','--head',self.head,fail=True)
        with sqlite3.connect(self.db) as c:self.assertEqual(c.execute('select count(*) from events').fetchone()[0],0)
    def test_duplicate_doi(self):
        p=write(self.a,[record(1),record(1)])
        self.runx('import',self.a,'--pin',p,'--allow','MIT','--head',self.head,fail=True)
    def test_truncated_and_changed_history(self):
        self.ingest();r=self.status();self.head=self.runx('mark',r[0]['doi'],'--evidence',r[0]['evidence'],'--state','checked','--head',self.head)['head']
        with sqlite3.connect(self.db) as c:c.execute('DELETE FROM events WHERE seq=2')
        self.runx('status','--head',self.head,fail=True)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE events SET body=x'7b7d'")
        self.runx('status','--head',self.head,fail=True)
    def test_stale_competitor(self):
        old=self.head;self.ingest();self.runx('import',self.a,'--pin',self.pin,'--allow','MIT','--head',old,fail=True)
        self.assertEqual(len(self.status()),7)
if __name__=='__main__':unittest.main()
