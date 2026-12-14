import json,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
import gatespool as g
R=Path('verified-run')
def v(n):return json.loads((R/(n+'.json')).read_text())
class Test(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.d=Path(self.t.name);self.db=self.d/'gate.db'
 def call(self,rows=None,p=None,w=None):
  return subprocess.run([sys.executable,'-B','gatespool.py','invoke',str(self.db),str(p or R/'fixture-policy.json'),str(w or R/'weights.json'),str(rows or R/'fixture-input.json')],capture_output=True)
 def file(self,n,x):p=self.d/n;p.write_text(g.enc(x));return p
 def test_positive_and_cache(self):
  r=self.call();self.assertEqual((r.returncode,r.stdout),(0,(R/'fixture-first.json').read_bytes()));self.assertEqual(json.loads(r.stdout)['requests'][-1]['state'],'cache')
 def test_exact_replay_no_extra_budget(self):
  self.call();r=self.call();self.assertEqual((r.returncode,r.stdout),(0,(R/'fixture-replay.json').read_bytes()))
 def test_conflict_rolls_back_earlier_valid(self):
  self.assertEqual(self.call().returncode,0)
  a=v('fixture-input');b={**a[1],'id':'new-valid'};c={**a[0],'vector':a[1]['vector']}
  r=self.call(self.file('bad.json',[b,c]));self.assertEqual(r.returncode,2);self.assertIn(b'conflicting input',r.stderr)
  with sqlite3.connect(self.db) as z:self.assertIsNone(z.execute("SELECT * FROM calls WHERE id='new-valid'").fetchone())
 def test_budget_rolls_back_all(self):
  p=v('fixture-policy');p['max_new_calls']=1;pf=self.file('small.json',p)
  self.assertEqual(self.call(p=pf).returncode,2)
  a=v('fixture-input')[:1];r=self.call(self.file('one.json',a),p=pf)
  self.assertEqual((r.returncode,json.loads(r.stdout)['used']),(0,1))
 def test_unknown_route(self):
  a=v('fixture-input');a[0]['route']='not-configured';self.assertEqual(self.call(self.file('wrong.json',a)).returncode,2)
 def test_tampered_model_hash(self):
  w=v('weights');w['mode']='multi';self.assertEqual(self.call(w=self.file('wrong_weights.json',w)).returncode,2)
 def test_rebound_policy_fails(self):
  self.assertEqual(self.call().returncode,0)
  p=v('fixture-policy');p['max_new_calls']=20;self.assertEqual(self.call(p=self.file('other.json',p)).returncode,2)
 def test_bad_vector(self):
  a=v('fixture-input');a[0]['vector']=[];self.assertEqual(self.call(self.file('wrong.json',a)).returncode,2)
 def test_eval(self):
  e=v('evaluation');self.assertEqual((e['heldout_rows'],e['holdout'][e['selected']]),(325,257))
