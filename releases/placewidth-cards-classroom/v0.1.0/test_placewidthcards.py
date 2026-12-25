import io,json,tempfile,subprocess,sys,zipfile
from pathlib import Path
from unittest import TestCase,mock
from placewidthcards import evaluate,bundle,sha,SCHEMA
def lesson(v):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",numbers=v)])).encode()
def ref(v):
 groups=dict.fromkeys(("1","2","3"));groups={k:[]for k in groups};entries=[]
 for i,n in enumerate(v,1):
  if n<10:w=1;low,high=0,9
  elif n<100:w=2;low,high=10,99
  else:w=3;low,high=100,999
  d=[];terms=[];rem=n
  for base in (100,10,1)[3-w:]:
   d.append(sum(rem>=base*k for k in range(1,10)));terms.append(d[-1]*base);rem-=terms[-1]
  entries.append(dict(position=i,number=n,width=w,digits=d,place_terms=terms,lower=low,upper=high,steps_to_next_width=(10 if w==1 else 100 if w==2 else 1000)-n));groups[str(w)].append(i)
 return dict(entries=entries,groups=groups,counts={k:len(v)for k,v in groups.items()})
class WidthTests(TestCase):
 def test_source(self):
  p=Path("upstream/width-fragment.txt").read_bytes();self.assertEqual(sha(p),"b662d3bce5368fe60aec6066725523e78b0dde149e9b4a3078a618e83b0c15a5")
  self.assertIn(p,Path("placewidthcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","width-fragment.txt"})
 def test_oracle(self):
  count=0
  for n in range(1000):
   v=[n,999-n];x=evaluate(lesson(v))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(v));count+=1
  self.assertEqual(count,1000)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"place_terms"',z.read("worksheet.txt"));self.assertIn(b'"place_terms"',z.read("answer-key.txt"))
 def test_invalid(self):
  for v in (None,[-1],[1000],[0.1],[True],[0]*13,["01"]):
   with self.assertRaises(ValueError):evaluate(lesson(v))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","placewidthcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("placewidthcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
