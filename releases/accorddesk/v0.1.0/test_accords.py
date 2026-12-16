import hashlib,json,subprocess,sys,tempfile,unittest,shutil
from pathlib import Path
H=Path(__file__).resolve().parent
def pin(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Workflow(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.d=Path(t.name);shutil.copytree(H/'fixtures',self.d,dirs_exist_ok=True)
  self.p=self.d/'policy.json';self.r=self.d/'requests.json'
 def runcli(self,bad=False):
  return subprocess.run([sys.executable,'-B',str(H/'accords.py'),str(self.p),str(self.r),str(self.d),'--policy-sha256','0'*64 if bad else pin(self.p),'--requests-sha256',pin(self.r)],capture_output=True)
 def replace(self,p,fn):
  x=json.loads(p.read_bytes());fn(x);p.write_text(json.dumps(x))
 def test_real_dossier(self):
  r=self.runcli();self.assertEqual(r.returncode,1);self.assertEqual(r.stdout,(self.d/'decision.json').read_bytes())
 def test_tampered_evidence_held(self):
  (self.d/'usgs-flow.md').write_text('not the evidence');x=json.loads(self.runcli().stdout)
  self.assertIn('agreement-evidence-missing-or-changed',x['results'][0]['holds'])
 def test_withdrawn_effective_date(self):
  self.replace(self.p,lambda x:x['agreements'][0].update(withdrawn='2026-12-16'))
  x=json.loads(self.runcli().stdout);self.assertIn('agreement-withdrawn',x['results'][0]['holds'])
 def test_bad_pin(self):self.assertEqual(self.runcli(True).returncode,2)
 def test_bad_date_interval(self):
  self.replace(self.p,lambda x:x['agreements'][0].update(expires='2025-01-01'));self.assertEqual(self.runcli().returncode,2)
 def test_duplicate_agreement(self):
  self.replace(self.p,lambda x:x['agreements'].append(x['agreements'][0]));self.assertEqual(self.runcli().returncode,2)
 def test_one_allowed(self):
  self.replace(self.r,lambda x:x.update(requests=x['requests'][:1]));self.assertEqual(self.runcli().returncode,0)
