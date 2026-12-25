import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from clamppair import evaluate,bundle,sha,SCHEMA,card
def lesson(a,b):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",first=a,second=b)])).encode()
class ClampTests(TestCase):
 def test_source(self):
  p=Path("upstream/clamp-fragment.txt").read_bytes();self.assertEqual(sha(p),"72b2c21faaa6331497352a65089e2d117ed466adf3fec06b8d2652bac18f524c")
  self.assertIn(p,Path("clamppair.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"NOTICE-rights-excerpt.txt","LICENSE","clamp-fragment.txt"})
 def test_oracle(self):
  refs={}
  for n in range(-20,121):
   distances=[abs(n-k)for k in range(101)];k=distances.index(min(distances))
   refs[n]=dict(value=n,clamped=k,region="inside"if n==k else "below"if k>n else "above",signed_adjustment=k-n,adjustment_magnitude=min(distances),second_clamp=k)
  cases=0
  for a,b in product(refs,repeat=2):
   p,q=refs[a],refs[b];x,y=p["clamped"],q["clamped"]
   old=abs(b-a);new=abs(y-x)
   exp=dict(first=p,second=q,original_signed_difference=b-a,clamped_signed_difference=y-x,original_gap=old,clamped_gap=new,gap_reduction=old-new,same_after_clamp=x==y,originally_equal=a==b)
   self.assertEqual(card(a,b),exp);self.assertLessEqual(new,old);cases+=1
  self.assertEqual(cases,19881)
  self.assertEqual(evaluate(lesson(-7,112))["cards"][0]["gap_reduction"],19)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b)))as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"gap_reduction"',z.read("worksheet.txt"));self.assertIn(b'"gap_reduction"',z.read("answer-key.txt"))
 def test_invalid(self):
  for a,b in [(-21,0),(0,121),(True,0),(1.0,0),(0,"1")]:
   with self.assertRaises(ValueError):evaluate(lesson(a,b))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-B","clamppair.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("clamppair.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
