import json,sys,subprocess,tempfile,unittest
from pathlib import Path
P=Path(__file__).parent;D=P/'data';F=P/'verified-run'
def run(*x):return subprocess.run([sys.executable,'-B',str(P/'cashfold.py'),*map(str,x)],capture_output=True)
class T(unittest.TestCase):
 def test_full_real_positive(self):
  q=run('audit',D/'treasury.json.gz');self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(json.loads(q.stdout)['checked'],678)
 def test_changed_cash_rejected(self):
  q=run('audit',D/'broken.json');self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(json.loads(q.stdout)['failed'],1)
 def test_fixture_predictions_exact(self):
  q=run('predict',F/'weights.json',F/'fixture.json');self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(F/'fixture-result.json').read_bytes())
 def test_bad_fields(self):
  self.assertEqual(run('audit',F/'fixture.json').returncode,2)
 def test_training_repeat(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'replay';q=run('train',D/'treasury.json.gz',p);self.assertEqual(q.returncode,0,q.stderr)
   self.assertEqual({f.name:f.read_bytes() for f in p.iterdir()},{f.name:f.read_bytes() for f in F.iterdir()})
