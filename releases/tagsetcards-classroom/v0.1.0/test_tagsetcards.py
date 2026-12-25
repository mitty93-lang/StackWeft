import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from tagsetcards import evaluate,bundle,sha,SCHEMA
def lesson(l,r):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",left=l,right=r)])).encode()
def canon(s):
 a=s.strip(" ").lower()
 if not a:return None
 prev=False
 for i,c in enumerate(a):
  sep=c in " -"
  if sep and (i==0 or i==len(a)-1 or prev):return None
  prev=sep
 return a
def ref(l):
 cs=[canon(s)for s in l];d=sorted(set(x for x in cs if x is not None))
 return dict(marks=[dict(position=i+1,mark=m,canonical=x)for i,(m,x)in enumerate(zip(l,cs))],distinct=d,duplicate_keys=[x for x in d if cs.count(x)>1],invalid_positions=[i+1 for i,x in enumerate(cs)if x is None])
class TagTests(TestCase):
 def test_source(self):
  p=Path("upstream/tag-fragment.txt").read_bytes();self.assertEqual(sha(p),"6d5cbdc810144ff05fba61979f31323644927ce9181c28298f210f371306f37f")
  self.assertIn(p,Path("tagsetcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","tag-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(5):
   for row in product("AaB -0",repeat=k):
    s="".join(row);l=[s,s.lower()];r=["a","B",s];a,b=ref(l),ref(r)
    x=evaluate(lesson(l,r))["cards"][0];self.assertEqual(x["left"],a);self.assertEqual(x["right"],b)
    P,Q=set(a["distinct"]),set(b["distinct"])
    self.assertEqual(x["intersection"],sorted(P&Q));self.assertEqual(x["left_only"],sorted(P-Q));self.assertEqual(x["right_only"],sorted(Q-P));self.assertEqual(x["union"],sorted(P|Q));n+=1
  self.assertEqual(n,1555)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
   self.assertNotIn(b'"intersection"',z.read("worksheet.txt"));self.assertIn(b'"intersection"',z.read("answer-key.txt"))
 def test_invalid(self):
  for a,b in [([1],[]),(["X"],[]),(["A"*17],[]),(["A"]*13,[]),(None,[]),([],["A\n"])]:
   with self.assertRaises(ValueError):evaluate(lesson(a,b))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","tagsetcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("tagsetcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
