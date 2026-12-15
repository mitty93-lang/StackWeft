import json,subprocess,sys,tempfile,unittest
from pathlib import Path
P=Path(__file__).parent;F=P/'verified-run'
def run(*x):return subprocess.run([sys.executable,'-B',str(P/'framereview.py'),*map(str,x)],capture_output=True)
class Tests(unittest.TestCase):
 def test_audit_exact_without_automatic_acceptance(self):
  q=run('audit',F/'weights.json',F/'fixture.json')
  self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(F/'fixture-result.json').read_bytes());self.assertFalse(json.loads(q.stdout)['approved'])
 def test_disposition_binds_audit_and_cannot_overwrite(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'disposition.json';target=F/'fixture-result.json'
   q=run('decide',target,'return',p);self.assertEqual(q.returncode,0,q.stderr);old=p.read_bytes()
   self.assertEqual(json.loads(old)['human_disposition'],'return');self.assertEqual(run('decide',target,'accept',p).returncode,2);self.assertEqual(old,p.read_bytes())
 def test_bad_shape(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'bad.json';p.write_text('{"frames":[[1,2],[1,2],[1,2]]}')
   self.assertEqual(run('audit',F/'weights.json',p).returncode,2)
 def test_bad_source_pin(self):
  self.assertEqual(run('train',F/'fixture.json','uncreated-dir').returncode,2)
 def test_fixed_holdout(self):
  d=json.loads((F/'evaluation.json').read_bytes())
  self.assertEqual((d['heldout_speakers'],d['heldout_framesets']),(3,205));self.assertLess(d['mae_frames'],d['median_baseline_mae'])
