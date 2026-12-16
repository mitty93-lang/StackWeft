import hashlib,json,pathlib,subprocess,sys,tempfile,unittest
R=pathlib.Path(__file__).resolve().parent
S=R/'shelf.json'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*extra,policy=R/'request.json',shelf=S,pin=None):
 return subprocess.run([sys.executable,str(R/'modelshelf.py'),str(shelf),'--catalogue-sha256',pin or digest(shelf),str(policy),'--policy-sha256',digest(policy),*map(str,extra)],capture_output=True,text=True)
class Check(unittest.TestCase):
 def test_exact_selected_model(self):
  x=run('--select','flowlesson','--archive',R/'demo/flowlesson.zip')
  self.assertEqual(x.returncode,0,x.stderr)
  d=json.loads(x.stdout)
  self.assertEqual(d['ordered_candidates'],['flowlesson'])
  self.assertEqual(d['intake']['weights_sha256'],'dee9c92fd959f798f3ec9f953199db49e6cc74be4cc3818f61a4634016ce3b59')
 def test_missing_declared_rights_held(self):
  x=run(policy=R/'request-science.json')
  self.assertEqual(x.returncode,0,x.stderr);d=json.loads(x.stdout)
  self.assertEqual(d['task_only_baseline'],2)
  self.assertEqual(d['ordered_candidates'],[])
  for a in ('critical-temperature','cyclemark'):
   self.assertIn('weight-license-not-declared-or-allowed',next(v for v in d['decisions'] if v['id']==a)['holds'])
 def test_mismatched_archive(self):
  x=run('--select','flowlesson','--archive',R/'request.json')
  self.assertEqual(x.returncode,2);self.assertFalse(x.stdout)
 def test_untrusted_shelf_pin(self):
  self.assertEqual(run(pin='0'*64).returncode,2)
 def test_tighter_budget(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'policy.json';a=json.loads((R/'request.json').read_bytes())
   a['max_archive_bytes']=15684;p.write_text(json.dumps(a))
   y=run(policy=p);self.assertEqual(y.returncode,0,y.stderr)
   self.assertEqual(json.loads(y.stdout)['ordered_candidates'],[])
 def test_manual_selection_cannot_bypass_policy(self):
  self.assertEqual(run('--select','critical-temperature',policy=R/'request-science.json').returncode,2)
