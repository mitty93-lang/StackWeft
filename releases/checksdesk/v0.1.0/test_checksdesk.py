import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).resolve().parent
F=P/"evidence/actions-facts.json"
class TestDesk(unittest.TestCase):
 def call(self,p=F,wrong=False):
  h="0"*64 if wrong else hashlib.sha256(p.read_bytes()).hexdigest()
  return subprocess.run([sys.executable,"-B",str(P/"checksdesk.py"),str(p),"--sha256",h],capture_output=True)
 def edit(self,fn):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);p=Path(t.name)/"case.json"
  x=json.loads(F.read_bytes());fn(x["runs"]);p.write_text(json.dumps(x));return self.call(p)
 def test_real_history(self):
  x=self.call();self.assertEqual(x.returncode,1);self.assertEqual(x.stdout,(P/"evidence/dispatch.json").read_bytes())
 def test_wrong_pin_rejected(self):self.assertEqual(self.call(wrong=True).returncode,2)
 def test_duplicate_attempt(self):self.assertEqual(self.edit(lambda x:x.append(x[0])).returncode,2)
 def test_reverse_times(self):self.assertEqual(self.edit(lambda x:x[0].update(finished="2000-01-01T00:00:00Z")).returncode,2)
 def test_control_recovery(self):
  for branch,want in [(None,0),("other",1)]:
   def apply(x):
    a=next(r for r in x if r["conclusion"]=="failure")
    x[:]=[a,dict(a,attempt=a["attempt"]+1,branch=branch or a["branch"],started="2099-01-01T00:00:00Z",finished="2099-01-01T00:00:10Z",conclusion="success",failed_steps=[])]
   self.assertEqual(self.edit(apply).returncode,want)
