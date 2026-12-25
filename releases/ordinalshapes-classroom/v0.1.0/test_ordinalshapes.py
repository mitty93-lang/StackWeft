from itertools import product
import io,json,tempfile,subprocess,sys,zipfile
from pathlib import Path
from unittest import TestCase,mock
from ordinalshapes import classify,evaluate,bundle,sha,SCHEMA
def oracle(s):
    def pos(x):return bool(x) and x[0] in "123456789" and all(c in "0123456789" for c in x)
    if pos(s):return dict(shape="single",numbers=[int(s)],ordered=None)
    a=s.split("-")
    if len(a)==2 and all(map(pos,a)):
        x,y=map(int,a);return dict(shape="span",numbers=[x,y],ordered=y>x)
    a=s.split(".")
    if len(a)==2 and a[0] and all(c in "0123456789" for c in a[0]) and pos(a[1]):
        return dict(shape="subindex",numbers=list(map(int,a)),ordered=None)
    return dict(shape="other",numbers=[],ordered=None)
class ShapeTests(TestCase):
 def test_source(self):
  p=Path("upstream/ordinal-fragment.txt").read_bytes();self.assertEqual(sha(p),"b435cf3174c83a289fc9d0a2e3eeb2fb646c12ced4871167a8efac35c5f0f4dc")
  self.assertIn(p,Path("ordinalshapes.py").read_bytes())
  self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","PROVENANCE-original.md","ordinal-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(1,6):
   for x in product("012.-",repeat=k):
    s="".join(x);self.assertEqual(classify(s),oracle(s));n+=1
  self.assertEqual(n,3905)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  for row in evaluate(b)["cards"]:
   for x in row["marks"]:self.assertEqual({k:v for k,v in x.items()if k!="mark"},oracle(x["mark"]))
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
   self.assertNotIn(b"'shape'",z.read("worksheet.txt"));self.assertIn(b"'shape'",z.read("answer-key.txt"))
 def test_invalid(self):
  for marks in [[],[2],["1a"],["1"*9],[""],["1"]*13,["١"],["1\n"]]:
   d=dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",marks=marks)])
   with self.assertRaises(ValueError):evaluate(json.dumps(d).encode())
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"out.zip";r=lambda *a:subprocess.run([sys.executable,"-OB","ordinalshapes.py",*a],capture_output=True)
   self.assertEqual(r("build","EXAMPLE.json",str(p)).returncode,0)
   self.assertEqual(r("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(r("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
   self.assertEqual(r("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("ordinalshapes.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
