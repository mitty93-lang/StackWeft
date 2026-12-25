import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from collections import deque,Counter
from pathlib import Path
from unittest import TestCase,mock
from tripletcards import evaluate,bundle,sha,SCHEMA
def lesson(s):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",row=s)])).encode()
def ref(s):
 q=deque([" "]+list(s)+[" "]);windows=[];freq=Counter()
 while len(q)>=3:
  a,b,c=q[0],q[1],q[2];w=a+b+c;freq[w]+=1;windows.append(dict(position=len(windows)+1,triplet=w));q.popleft()
 return dict(row=s,padded=" "+s+" ",windows=windows,frequency=dict(freq),window_count=len(windows),distinct_count=len(freq),repeated_occurrences=sum(v-1 for v in freq.values()))
class TripletTests(TestCase):
 def test_source(self):
  p=Path("upstream/triplet-fragment.txt").read_bytes();self.assertEqual(sha(p),"a8bd4002f6a0e3d99374c690c8c7431c1f5380847099533ff1c5b548cd23d112")
  self.assertIn(p,Path("tripletcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","triplet-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(7):
   for row in product("AB01",repeat=k):
    s="".join(row);x=evaluate(lesson(s))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(s));n+=1
  self.assertEqual(n,5461)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
   self.assertNotIn(b'"frequency"',z.read("worksheet.txt"));self.assertIn(b'"frequency"',z.read("answer-key.txt"))
 def test_invalid(self):
  for s in ("a","A B","A"*25,None,1,"A\n"):
   with self.assertRaises(ValueError):evaluate(lesson(s))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","tripletcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("tripletcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
