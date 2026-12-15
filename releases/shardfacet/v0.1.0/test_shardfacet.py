import sys,subprocess,tempfile,json,unittest
from pathlib import Path
P=Path(__file__).parent;F=P/'verified-run'
def run(*x):return subprocess.run([sys.executable,'-B',str(P/'shardfacet.py'),*map(str,x)],capture_output=True)
class T(unittest.TestCase):
 def test_exact_model_fixture(self):
  r=run('predict',F/'weights.json',F/'fixture.json');self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(F/'fixture-result.json').read_bytes())
 def test_local_merge_and_duplicate_rejection(self):
  with tempfile.TemporaryDirectory() as d:
   a,b=[Path(d)/x for x in ('a','b')]
   for p,k in [(a,'shard-a.json'),(b,'shard-b.json')]:
    r=run('summarize',F/k);self.assertEqual(r.returncode,0,r.stderr);p.write_bytes(r.stdout)
   r=run('merge',a,b);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)['records'],4)
   self.assertEqual(run('merge',b,a).stdout,r.stdout)
   self.assertEqual(run('merge',a,a).returncode,2)
 def test_invalid_shape(self):
  self.assertEqual(run('summarize',F/'fixture.json').returncode,2)
 def test_pin(self):
  self.assertEqual(run('train',F/'fixture.json','unused').returncode,2)
 def test_benchmark(self):
  e=json.loads((F/'evaluation.json').read_bytes());self.assertEqual((e['train'],e['heldout'],e['top1'],e['top5']),(1200,400,184,290))
