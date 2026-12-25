import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from keypathcards import evaluate,bundle,sha,SCHEMA
def lesson(m):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",marks=m)])).encode()
def ref(marks):
 entries=[];groups={};dup=[];other=[]
 for i,s in enumerate(marks,1):
  p=s.split(".")
  valid=len(p) in (1,2) and all(x and x[0] in "ABab" and all(c in "ABab01-" for c in x)for x in p)
  if not valid:entries.append(dict(position=i,mark=s,shape="other",base=None,child=None));other.append(i);continue
  b=p[0];c=p[1]if len(p)==2 else None
  entries.append(dict(position=i,mark=s,shape="child" if c is not None else "base",base=b,child=c))
  if b not in groups:groups[b]=dict(base_positions=[],children={})
  if c is None:groups[b]["base_positions"].append(i)
  else:
   if c not in groups[b]["children"]:groups[b]["children"][c]=[]
   groups[b]["children"][c].append(i)
  if marks.count(s)>1 and s not in dup:dup.append(s)
 return dict(entries=entries,groups=groups,duplicate_marks=sorted(dup),other_positions=other)
class KeyTests(TestCase):
 def test_source(self):
  p=Path("upstream/key-fragment.txt").read_bytes();self.assertEqual(sha(p),"6d30bb4856deea571ea09c76ff3b1fa253a923f0b282bea83679d5e2b37e78bb")
  self.assertIn(p,Path("keypathcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","key-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(5):
   for row in product("AaB0.-",repeat=k):
    s="".join(row);v=[s,s,"A.B","A","a.B"];x=evaluate(lesson(v))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(v));n+=1
  self.assertEqual(n,1555)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"groups"',z.read("worksheet.txt"));self.assertIn(b'"groups"',z.read("answer-key.txt"))
 def test_invalid(self):
  for v in (["xyz"],[1],["A"*15],["A"]*13,["A\n"],None):
   with self.assertRaises(ValueError):evaluate(lesson(v))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","keypathcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("keypathcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
