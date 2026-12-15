import hashlib,json,shutil,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
H=Path(__file__).parent
class Workflow(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory();self.addCleanup(self.d.cleanup)
        self.root=Path(self.d.name);self.src=self.root/'evidence';shutil.copytree(H/'evidence',self.src)
        self.plan=self.root/'plan.json';self.plan.write_bytes((H/'demo-plan.json').read_bytes())
        self.db=self.root/'state.db'
    def cli(self,*a,code=0):
        p=subprocess.run([sys.executable,'-B',str(H/'weaverun.py'),str(self.plan),str(self.src),str(self.db),*a],capture_output=True,timeout=12)
        self.assertEqual(p.returncode,code,p.stderr.decode());return p
    def change(self,fn):
        x=json.loads(self.plan.read_bytes());fn(x);self.plan.write_text(json.dumps(x))
    def test_authentic_restart_equal_to_one_shot(self):
        p=self.cli('--steps','2');a=json.loads(p.stdout)
        self.assertEqual(a['status'],'PENDING'); self.assertEqual(len(a['nodes']),2)
        p=self.cli('--retained-head',a['journal_head_sha256']);self.assertEqual(p.stdout,(H/'DEMO-RESULT.json').read_bytes())
        p=self.cli();d=json.loads(p.stdout);self.assertEqual(len(d['nodes']),6)
        self.assertEqual(d['nodes']['custodyroster-archive']['members'],13)
        self.assertEqual(d['nodes']['releasegate-archive']['members'],21)
    def test_one_corrupt_branch_other_still_runs(self):
        p=self.src/'custodyroster.zip';p.write_bytes(p.read_bytes()+b'!')
        x=json.loads(self.cli(code=3).stdout)
        n=x['nodes'];self.assertEqual(x['status'],'HOLD')
        self.assertEqual([n[k]['state'] for k in ['custodyroster-archive','custodyroster-ready','releasegate-ready','publish-evidence-ready']],['FAIL','BLOCKED','PASS','BLOCKED'])
    def test_anchored_truncation(self):
        head=json.loads(self.cli().stdout)['journal_head_sha256']
        with sqlite3.connect(self.db) as d:d.execute('DELETE FROM steps WHERE num=6')
        self.assertIn(b'checkpoint missing',self.cli('--retained-head',head,code=2).stderr)
    def test_input_change_resumption_rejected(self):
        self.cli('--steps','2')
        p=self.src/'custodyroster.zip';p.write_bytes(p.read_bytes()+b'!')
        self.assertIn(b'completed input evidence changed',self.cli(code=2).stderr)
    def test_plan_mutation_and_unknown_ops(self):
        self.cli('--steps','1')
        self.change(lambda x:x.update(id='changed-plan'))
        self.assertIn(b'belongs to another',self.cli(code=2).stderr)
        self.change(lambda x:x['nodes'][0].update(op='unknown'))
        self.assertIn(b'unsupported node',self.cli(code=2).stderr)
    def test_cycle_and_path_traversal(self):
        self.change(lambda x:x['nodes'][0].update(after=['publish-evidence-ready']))
        self.assertIn(b'cycle',self.cli(code=2).stderr)
        self.change(lambda x:x['nodes'][0].update(after=[],path='../bad'))
        self.assertIn(b'invalid relative',self.cli(code=2).stderr)
    def test_journal_tamper(self):
        self.cli('--steps','1')
        with sqlite3.connect(self.db) as d:d.execute("UPDATE steps SET result=CAST(? AS BLOB) WHERE num=1",('{"state":"PASS"}',))
        self.assertIn(b'journal integrity',self.cli(code=2).stderr)
    def test_repinned_zip_cannot_hide_altered_member(self):
        import zipfile
        p=self.src/'custodyroster.zip';tmp=self.root/'altered.zip'
        with zipfile.ZipFile(p) as old,zipfile.ZipFile(tmp,'w') as z:
            for k in old.namelist():z.writestr(k,old.read(k)+(b'\n' if k=='README.md' else b''))
        shutil.copyfile(tmp,p)
        self.change(lambda x:x['nodes'][1].update(sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
        d=json.loads(self.cli(code=3).stdout)
        self.assertEqual(d['nodes']['custodyroster-archive']['reason'],'bad archive member SHA-256')
