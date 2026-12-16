import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
H=Path(__file__).resolve().parent

class Workflow(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.h=Path(t.name)
        self.src=self.h/"s.json"; self.src.write_bytes((H/"demo/snapshot.json").read_bytes())
        self.policy=self.h/"a.json"; self.policy.write_bytes((H/"demo/approval.json").read_bytes())
    def runcli(self,action="review",wrong=False):
        def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
        a=[sys.executable,"-B",str(H/"registryintake.py"),str(self.src),"--snapshot-sha256","0"*64 if wrong else digest(self.src),action]
        if action=="review":
            a.extend([str(self.policy),"--approvals-sha256",digest(self.policy)])
        return subprocess.run(a,capture_output=True,check=False)
    def mutate(self,fn):
        d=json.loads(self.src.read_bytes());fn(d);self.src.write_text(json.dumps(d))
    def test_genuine_end_to_end(self):
        x=self.runcli();self.assertEqual(x.returncode,0);self.assertEqual(x.stdout,(H/"demo/report.json").read_bytes())
        y=json.loads(x.stdout);self.assertEqual(y["summary"]["latest_name_baseline"],3)
        self.assertEqual(y["summary"]["reviewed_catalogue"],1)
        self.assertIn("delivery-class-outside-review",[r["reason"] for r in y["holds"]])
    def test_rerun_deterministic(self):
        self.assertEqual(self.runcli().stdout,self.runcli().stdout)
    def test_wrong_anchor(self):
        self.assertEqual(self.runcli(wrong=True).returncode,2)
    def test_conflicting_latest_holds_entire_input(self):
        self.mutate(lambda d:d["rows"][0].update(latest=True))
        self.assertEqual(self.runcli().returncode,2)
    def test_loss_of_approved_version_is_recorded(self):
        self.mutate(lambda d:d.update(rows=[r for r in d["rows"] if r["name"]!="ac.tandem/docs-mcp"]))
        p=json.loads(self.runcli().stdout);self.assertEqual(p["summary"]["reviewed_catalogue"],0)
        self.assertIn("approved-version-not-in-snapshot",[r["reason"] for r in p["holds"]])
    def test_record_drift_requires_new_review(self):
        self.mutate(lambda d:next(r for r in d["rows"] if r["name"]=="ac.tandem/docs-mcp" and r["latest"]).update(classes=["local_package","remote_transport"]))
        p=json.loads(self.runcli().stdout);self.assertEqual(p["summary"]["reviewed_catalogue"],0)
        self.assertIn("record-changed",[r["reason"] for r in p["holds"]])
    def test_deprecated_version_not_visible(self):
        self.mutate(lambda d:next(r for r in d["rows"] if r["name"]=="ac.tandem/docs-mcp" and r["latest"]).update(status="deprecated"))
        p=json.loads(self.runcli().stdout);self.assertEqual(p["summary"]["reviewed_catalogue"],0)
        self.assertIn("not-active",[r["reason"] for r in p["holds"]])
    def test_extra_fields_rejected_in_projected_snapshot(self):
        self.mutate(lambda d:d["rows"][0].update(command="ignored"))
        self.assertEqual(self.runcli("facts").returncode,2)
