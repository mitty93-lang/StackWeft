import io,json,tempfile,subprocess,sys,zipfile
from fractions import Fraction as F
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from millionthcards import evaluate,bundle,sha,SCHEMA,PINS
def lesson(v):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="q",decimals=v)])).encode()
def ref(s):
 sign=-1 if s.startswith("-")else 1;p=s.lstrip("-").split(".");digits=p[1]if len(p)==2 else ""
 n=sign*int(p[0]+digits);d=10**len(digits);a=F(n,d);z=a*10**6
 q,rem=divmod(z.numerator,z.denominator);hi=q+(rem!=0)
 return dict(decimal=s,exact=str(a),scaled_exact=str(z),is_integral=rem==0,scaled_integer=q if rem==0 else None,lower_integer=q,upper_integer=hi,lower_value=str(F(q,10**6)),upper_value=str(F(hi,10**6)),fraction_above_lower=str(F(rem,z.denominator)))
class MillionthTests(TestCase):
 def test_source(self):
  self.assertEqual(PINS,{"scale-constant.txt":"e5c6cff972b3d80d0b32aefd65d8a9a4c01c3a8117348d87a7c407aa75d3e7d1","scale-expression.txt":"5f4f4b3f38167f177449538db48b633f2b48340e72372c20602f8219037eb722"})
  for n,h in PINS.items():
   b=(Path("upstream")/n).read_bytes();self.assertEqual(sha(b),h);self.assertIn(b,Path("millionthcards.py").read_bytes())
  self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","scale-constant.txt","scale-expression.txt"})
 def test_oracle(self):
  n=0
  for si,w,d,k in product(("", "-"),range(5),range(1,9),range(20)):
   s=si+str(w)+"."+str(k%(10**d)).zfill(d);g=evaluate(lesson([s]))["cards"][0]["decimals"][0];self.assertEqual(g,ref(s));n+=1
  self.assertEqual(n,1600)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  for c in evaluate(b)["cards"]:
   for v in c["decimals"]:self.assertEqual(v,ref(v["decimal"]))
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"scaled_exact"',z.read("worksheet.txt"));self.assertIn(b'"scaled_exact"',z.read("answer-key.txt"))
 def test_invalid(self):
  for v in (["13"],["12.00000001"],["1e-6"],["01.2"],[".1"],["1.123456789"],[1.2],[True],[]): 
   with self.assertRaises(ValueError):evaluate(lesson(v))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","millionthcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("millionthcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
