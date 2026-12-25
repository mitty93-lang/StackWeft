import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from earliersetcards import evaluate,bundle,sha,SCHEMA
def lesson(r,v):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",row=r,requirements=v)])).encode()
def ref(r,v):
 entries=[]
 for i,(x,q)in enumerate(zip(r,v)):
  earlier=[s for s in "ABCD"if s in r[:i]];present=[s for s in "ABCD"if s in q and s in r[:i]];missing=[s for s in "ABCD"if s in q and s not in r[:i]]
  entries.append(dict(position=i+1,symbol=x,required=q,earlier=earlier,present=present,missing=missing,missing_later=[s for s in missing if s in r[i+1:]],missing_not_later=[s for s in missing if s not in r[i+1:]]))
 return dict(row=r,requirements=v,entries=entries,all_present_count=sum(not e["missing"]for e in entries),missing_count=sum(bool(e["missing"])for e in entries))
class EarlierTests(TestCase):
 def test_source(self):
  p=Path("upstream/prefix-fragment.txt").read_bytes();self.assertEqual(sha(p),"ee5f0a84d0e4d32562804cb53fcf631f007252d97d40c55ff1df2d0a2f5c0d04")
  self.assertIn(p,Path("earliersetcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE-SYNTHICSOFT-ATTRIBUTION","prefix-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(5):
   for row in product("ABCD",repeat=k):
    r=list(row)
    for m in range(16):
     # Rotate the set per position to cover differing requirements.
     v=[[s for j,s in enumerate("ABCD")if ((m+i)%16)&(1<<j)]for i in range(k)]
     x=evaluate(lesson(r,v))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(r,v));n+=1
  self.assertEqual(n,5456)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  for x in evaluate(b)["cards"]:self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(x["row"],x["requirements"]))
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"all_present_count"',z.read("worksheet.txt"));self.assertIn(b'"all_present_count"',z.read("answer-key.txt"))
 def test_invalid(self):
  for r,v in [(["E"],[[]]),(["A"],[]),(["A"],[["A","A"]]),(["A"],[["E"]]),(["A"]*9,[[]]*9),(["A"],[None])]:
   with self.assertRaises(ValueError):evaluate(lesson(r,v))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","earliersetcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("earliersetcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
