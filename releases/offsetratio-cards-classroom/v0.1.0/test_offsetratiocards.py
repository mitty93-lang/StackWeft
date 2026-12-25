import io,json,tempfile,subprocess,sys,zipfile
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from offsetratiocards import evaluate,bundle,sha,SCHEMA
def lesson(a,b):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",pairs=[[a,b]])])).encode()
def ref(a,b):
 lo,hi=min(a,b),max(a,b)
 shifted=F(hi+1,lo+1)
 return dict(first=a,second=b,lower=str(F(lo,20)),upper=str(F(hi,20)),plain_ratio=str(F(hi,lo))if lo else None,offset_ratio=str(shifted),plain_minus_offset=str(F(hi-lo,lo*(lo+1)))if lo else None,offset_minus_one=str(F(hi-lo,lo+1)))
class OffsetTests(TestCase):
 def test_source(self):
  p=Path("upstream/ratio-fragment.txt").read_bytes();self.assertEqual(sha(p),"9f998bab4f75c35dc1bcfbed923d58935d80e7b2c1a689a735db358c6ea31bd2")
  self.assertIn(p,Path("offsetratiocards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","ratio-fragment.txt"})
 def test_oracle(self):
  n=0
  for a,b in product(range(21),repeat=2):
   x=evaluate(lesson(a,b))["cards"][0]["pairs"][0];self.assertEqual(x,ref(a,b));n+=1
  self.assertEqual(n,441)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
   self.assertNotIn(b'"offset_ratio"',z.read("worksheet.txt"));self.assertIn(b'"offset_ratio"',z.read("answer-key.txt"))
 def test_invalid(self):
  for a,b in [(-1,1),(0,21),(True,1),(0.0,1),(1,None)]:
   with self.assertRaises(ValueError):evaluate(lesson(a,b))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","offsetratiocards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("offsetratiocards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
