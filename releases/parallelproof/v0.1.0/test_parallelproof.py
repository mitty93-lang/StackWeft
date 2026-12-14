import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import parallelproof as p
R=Path('verified-run')
class Test(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name)
 def cmd(self,*a):
  return subprocess.run([sys.executable,'-B','parallelproof.py',*map(str,a)],capture_output=True)
 def bad(self,x):
  f=self.d/'bad.json';f.write_text(p.enc(x),encoding='utf8');return self.cmd('verify',f,R/'fixture-manifest.json')
 def test_exact_pin(self):
  o=self.cmd('pin',R/'fixture.json');self.assertEqual((o.returncode,o.stdout),(0,(R/'fixture-manifest.json').read_bytes()))
 def test_verify(self):
  x=self.cmd('verify',R/'fixture.json',R/'fixture-manifest.json');self.assertEqual(json.loads(x.stdout),{'rows':6,'locales':6,'status':'exact'})
 def test_complete_qualification(self):
  o=self.cmd('qualify',R/'fixture.json',R/'fixture-manifest.json',R/'weights.json');self.assertEqual((o.returncode,o.stdout),(0,(R/'fixture-result.json').read_bytes()))
 def test_swapped_rows_fail(self):
  x=p.read(R/'fixture.json');a,b=x[:2];l=p.LANG[0];a['segments'][l],b['segments'][l]=b['segments'][l],a['segments'][l];r=self.bad(x)
  self.assertEqual(r.returncode,2);self.assertIn(b'digest',r.stderr)
 def test_missing_locale_fails(self):
  x=p.read(R/'fixture.json');del x[0]['segments'][p.LANG[1]];self.assertEqual(self.bad(x).returncode,2)
 def test_duplicate_id_fails(self):
  x=p.read(R/'fixture.json');x[1]['id']=x[0]['id'];self.assertEqual(self.bad(x).returncode,2)
 def test_unicode_changes_exact_pin(self):
  x=p.read(R/'fixture.json');x[0]['segments'][p.LANG[1]]+='!';self.assertEqual(self.bad(x).returncode,2)
 def test_holdout_benchmark(self):
  e=p.read(R/'evaluation.json');self.assertGreater(e['holdout_rows'],5900);self.assertEqual(e['selected'],1);self.assertGreater(e['heldout_metrics'][1]['right'],e['heldout_metrics'][0]['right'])
