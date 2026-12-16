import json,tempfile,unittest,subprocess,sys,hashlib
from pathlib import Path
P=Path(__file__).resolve().parent
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Test(unittest.TestCase):
 def test_complete_actual_demo(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"ran";subprocess.run([sys.executable,"-B",str(P/"demo_run.py"),str(p)],check=True)
   expected=P/"expected"; self.assertEqual({f.name for f in p.iterdir()},{f.name for f in expected.iterdir()})
   for f in p.iterdir():self.assertEqual(f.read_bytes(),(expected/f.name).read_bytes())
 def test_invalid_state_pin(self):
  q=subprocess.run([sys.executable,"-B",str(P/"rollgate.py"),str(P/"expected/initial.json"),"--state-sha256","0"*64,"start",str(P/"demo/candidate.zip")],capture_output=True)
  self.assertEqual(q.returncode,2)
 def test_invalid_candidate_pin(self):
  q=subprocess.run([sys.executable,"-B",str(P/"rollgate.py"),str(P/"expected/initial.json"),"--state-sha256",h(P/"expected/initial.json"),"start",str(P/"demo/fallback.zip")],capture_output=True)
  self.assertEqual(q.returncode,2)
 def test_promotion_moves_only_pinned_package(self):
  d=json.loads((P/"expected/promoted.json").read_bytes());self.assertEqual(d["active_sha"],h(P/"demo/candidate.zip"))
