import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from escapecards import evaluate,bundle,sha,SCHEMA
def lesson(s):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",notation=s)])).encode()
def oracle(s):
 marked=tuple(map(chr,[92,124,42,95,91,93,60,62,33,35]))
 out=[];positions=[]
 for i,c in enumerate(s,1):
  if c in marked:out.append(chr(92));positions.append(i)
  out.append(c)
 return dict(original=s,escaped="".join(out),marked_positions=positions,original_length=len(s),added_length=len(positions),escaped_length=len(out))
class EscapeTests(TestCase):
 def test_source(self):
  p=Path("upstream/escape-fragment.txt").read_bytes()
  self.assertEqual(sha(p),"b3a0f0dc77e9fb8b498567ff9fdff3211505e5410cf08347c755ad87e66b3b07")
  self.assertIn(p,Path("escapecards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","escape-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(5):
   for row in product("A*|\\#",repeat=k):
    s="".join(row);g=evaluate(lesson(s))["cards"][0];self.assertEqual({k:v for k,v in g.items()if k!="id"},oracle(s));n+=1
  for c in "A B012.,-\\|*_[]<>!#":
   for pos in range(3):
    s="A"*pos+c+"B"*(2-pos);g=evaluate(lesson(s))["cards"][0];self.assertEqual({k:v for k,v in g.items()if k!="id"},oracle(s));n+=1
  self.assertEqual(n,838)
 def test_example(self):
  x=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(x),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(x))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"escaped_length"',z.read("worksheet.txt"));self.assertIn(b'"escaped_length"',z.read("answer-key.txt"))
 def test_invalid(self):
  for s in ("https://",None,"A\n","A"*41,1,"é"):
   with self.assertRaises(ValueError):evaluate(lesson(s))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","escapecards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("escapecards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
