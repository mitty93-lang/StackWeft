import shutil,tempfile,unittest,subprocess,sys,json
from pathlib import Path
import weightvault as a
R=Path('verified-run')
class Test(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.d=Path(self.t.name)/'copy';shutil.copytree(R,self.d)
 def cli(self,*x):return subprocess.run([sys.executable,'-B','weightvault.py',*map(str,x)],capture_output=True)
 def test_verify(self):self.assertEqual(json.loads(self.cli('verify',self.d).stdout)['status'],'verified')
 def test_complete(self):
  p=self.cli('predict',self.d,self.d/'example.json');self.assertEqual((p.returncode,p.stdout),(0,(R/'example-result.json').read_bytes()))
 def test_tamper_fails_distinct_workflow(self):
  p=self.d/'model.safetensors';b=bytearray(p.read_bytes());b[-1]^=1;p.write_bytes(b)
  q=self.cli('predict',self.d,self.d/'example.json');self.assertEqual(q.returncode,2);self.assertIn(b'integrity mismatch',q.stderr)
 def test_bad_header_even_with_new_manifest(self):
  p=self.d/'model.safetensors';b=b'\0'*len(p.read_bytes());p.write_bytes(b)
  m=a.load(self.d/'manifest.json');m['files'][p.name]={'sha256':a.h(b),'bytes':len(b)};a.write(self.d/'manifest.json',m)
  self.assertEqual(self.cli('verify',self.d).returncode,2)
 def test_mixed_weights_even_with_new_manifest(self):
  p=self.d/'weights.json';j=a.load(p);j['weights'][0]+=1;a.write(p,j)
  b=p.read_bytes();m=a.load(self.d/'manifest.json');m['files'][p.name]={'sha256':a.h(b),'bytes':len(b)};a.write(self.d/'manifest.json',m)
  q=self.cli('verify',self.d);self.assertEqual(q.returncode,2);self.assertIn(b'diverge',q.stderr)
 def test_tensor_helper(self):self.assertEqual(a.decode(a.tensor([1,2.5])),(1.0,2.5))
 def test_bad_feature(self):
  p=self.d/'bad.json';a.write(p,[{'type':'video','hour':25,'weekend':False}])
  self.assertEqual(self.cli('predict',self.d,p).returncode,2)
 def test_heldout(self):
  e=a.load(R/'evaluation.json');self.assertEqual((e['heldout'],e['selected']),(3976,'global'));self.assertEqual(e['heldout_mae']['global'],min(e['heldout_mae'].values()))
