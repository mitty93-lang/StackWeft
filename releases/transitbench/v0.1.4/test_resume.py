import json,subprocess,sys,unittest
from pathlib import Path
import resume as m
class Test(unittest.TestCase):
 def test_cli(self):
  p=Path(__file__).resolve().parent
  plan=json.loads((p/'fixture-plan.json').read_bytes())
  a=dict(plan=m.sha(plan),completed=plan['selected'][:1],purpose='manual_progress_only',window=['2026-12-17T10:00:00Z','2026-12-17T11:00:00Z'])
  def run(v,t='2026-12-17T10:30:00Z',pin=None):
   return subprocess.run([sys.executable,'-B',str(p/'resume.py'),'--plan-sha256',m.sha(plan),'--ack-sha256',pin or m.sha(v),'--as-of',t],input=m.enc(dict(plan=plan,ack=v)),capture_output=True)
  z=run(a);self.assertEqual(z.returncode,0,z.stderr)
  o=json.loads(z.stdout);self.assertEqual((o['remaining_selected_count'],o['deferred_count'],o['manual_completed_count']),(1,1,1))
  self.assertNotIn('remaining_selected',o)
  for z in [run(a,'2026-12-17T11:00:00Z'),run(a,'2026-12-17T09:00:00Z'),run(a|{'completed':plan['deferred']}),run(a|{'plan':'0'*64}),run(a|{'purpose':'dispatch'}),run(a|{'override':True}),run(a,pin='0'*64)]:
   self.assertEqual((z.returncode,z.stdout),(2,b''))
