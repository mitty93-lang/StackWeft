import hashlib,json,shutil,sys,tempfile,unittest,subprocess
from pathlib import Path
H=Path(__file__).resolve().parent
class Docket(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
  shutil.copytree(H/"demo",self.p,dirs_exist_ok=True);self.m=self.p/"manifest.json"
 def run_profile(self,profile,wrong=False):
  return subprocess.run([sys.executable,"-B",str(H/"docket.py"),str(self.m),"--sha256",("0"*64 if wrong else hashlib.sha256(self.m.read_bytes()).hexdigest()),str(self.p),"--profile",profile],capture_output=True)
 def mutate(self,fn):
  d=json.loads(self.m.read_bytes());fn(d);self.m.write_text(json.dumps(d))
 def test_study_exact(self):
  x=self.run_profile("historical-study");self.assertEqual(x.returncode,0);self.assertEqual(x.stdout,(self.p/"historical-report.json").read_bytes())
 def test_expand_exact_hold(self):
  x=self.run_profile("expanded-pilot");self.assertEqual(x.returncode,1);self.assertEqual(x.stdout,(self.p/"expanded-report.json").read_bytes())
 def test_content_change(self):
  (self.p/"evaluation.json").write_text("{}");self.assertEqual(self.run_profile("historical-study").returncode,1)
 def test_wrong_pin(self):self.assertEqual(self.run_profile("historical-study",True).returncode,2)
 def test_not_an_independent_declared_role(self):
  self.mutate(lambda d:d["claims"]["provenance"].update(reviewer="release-owner-role"));self.assertEqual(self.run_profile("historical-study").returncode,1)
 def test_path_refused(self):
  self.mutate(lambda d:d["claims"]["provenance"].update(file="../SOURCE.md"));self.assertEqual(self.run_profile("historical-study").returncode,2)
 def test_review_hold(self):
  self.mutate(lambda d:d["claims"]["provenance"].update(finding="hold"));self.assertEqual(self.run_profile("historical-study").returncode,1)
