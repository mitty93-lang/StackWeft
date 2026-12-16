import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class Test(unittest.TestCase):
 def setUp(self):
  t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.p=Path(t.name)
  self.w=self.p/'w.json';self.w.write_bytes((H/'bound/workload.json').read_bytes())
  self.s=self.p/'s.json';self.s.write_bytes((H/'bound/plan.json').read_bytes())
 def perform(self,verify=False,bad=False):
  args=[sys.executable,'-B',str(H/'computeweave.py'),str(self.w),'--sha256','0'*64 if bad else sha(self.w),'verify' if verify else 'plan']
  if verify:args += [str(self.s),'--plan-sha256',sha(self.s)]
  return subprocess.run(args,capture_output=True)
 def edit(self,p,fn):
  d=json.loads(p.read_bytes());fn(d);p.write_text(json.dumps(d))
 def test_exact_plan(self):self.assertEqual(self.perform().stdout,self.s.read_bytes())
 def test_verify(self):self.assertEqual(self.perform(True).returncode,0)
 def test_forged_interval(self):
  self.edit(self.s,lambda q:q['candidate']['placed'][0].update(end=0));self.assertEqual(self.perform(True).returncode,2)
 def test_bad_pin(self):self.assertEqual(self.perform(bad=True).returncode,2)
 def test_missing_dependency(self):
  self.edit(self.w,lambda q:q['jobs'][0].update(after=['missing']));self.assertEqual(self.perform().returncode,2)
 def test_cyclic_dependency(self):
  self.edit(self.w,lambda q:q['jobs'][0].update(after=[q['jobs'][0]['id']]));self.assertEqual(self.perform().returncode,2)
 def test_maintenance_impossible(self):
  self.edit(self.w,lambda q:q.update(blackouts=[[0,10,2],[0,10,1]]));self.assertEqual(self.perform().returncode,2)
 def test_predecessor_held_blocks_child(self):
  def change(q):
   a,b=q['jobs'][:2];a.update(deadline=1);b.update(after=[a['id']]);q['jobs']=[a,b]
  self.edit(self.w,change);r=self.perform();self.assertEqual(r.returncode,0)
  self.assertIn('dependency-held',[x['reason'] for x in json.loads(r.stdout)['candidate']['held']])
