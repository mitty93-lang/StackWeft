import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from alnumruncards import evaluate,bundle,sha,SCHEMA
def lesson(x):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",row=x)])).encode()
def ref(s):
 def kind(c):
  return "letters" if c in "ABab" else "digits" if c in "01" else None
 runs=[];seps=[];i=0;counts=dict(letters=0,digits=0)
 while i<len(s):
  k=kind(s[i])
  if k is None:seps.append(i+1);i+=1;continue
  j=i+1
  while j<len(s) and kind(s[j])==k:j+=1
  v=s[i:j];runs.append(dict(start=i+1,end=j,literal=v,kind=k,normalized=v.lower()));counts[k]+=1;i=j
 return dict(row=s,runs=runs,separators=seps,normalized=" ".join(v["normalized"]for v in runs),counts=counts,run_count=len(runs),separator_count=len(seps))
class RunTests(TestCase):
 def test_source(self):
  p=Path("upstream/run-fragment.txt").read_bytes();self.assertEqual(sha(p),"f4c44d64970fd64cb541fc6f818a9197970db9e9b43da7509684ff76e418ecec")
  self.assertIn(p,Path("alnumruncards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","run-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(6):
   for row in product("Aa0- ",repeat=k):
    s="".join(row);x=evaluate(lesson(s))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(s));n+=1
  self.assertEqual(n,3906)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  for x in evaluate(b)["cards"]:self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(x["row"]))
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"run_count"',z.read("worksheet.txt"));self.assertIn(b'"run_count"',z.read("answer-key.txt"))
 def test_invalid(self):
  for s in ("ABC","2","A"*25,None,1,"A\n"):
   with self.assertRaises(ValueError):evaluate(lesson(s))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","alnumruncards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("alnumruncards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
