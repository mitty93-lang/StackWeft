import io,json,tempfile,subprocess,sys,zipfile
from pathlib import Path
from unittest import TestCase,mock
from sixtyplace import evaluate,bundle,sha,SCHEMA,card
def lesson(n):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",number=n)])).encode()
def witness(d):
 h,m,l=d;return dict(notation=":".join(str(x).zfill(2)for x in d),digits=list(d),place_values=[sum([3600]*h),sum([60]*m),l],reconstructed=sum([3600]*h+[60]*m+[1]*l))
class PlaceTests(TestCase):
 def test_source(self):
  p=Path("upstream/notation-fragment.txt").read_bytes();self.assertEqual(sha(p),"f3b79368efb57f869e3c2c7e6ac2ad9a5c3ae688cc80373e58955f9a7dd04885")
  self.assertIn(p,Path("sixtyplace.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"NOTICE","LICENSE","notation-fragment.txt"})
 def test_oracle(self):
  digits=[(a,b,c)for a in range(13)for b in range(60)for c in range(60)]
  cases=0
  for n,(d,e)in enumerate(zip(digits,digits[1:])):
   if n>43199:break
   p,q=witness(d),witness(e)
   expected=dict(number=n,current=p,successor=q,successor_number=n+1,changed_places=[i for i in (1,2,3)if d[i-1]!=e[i-1]],low_carry=e[2]==0,middle_carry=e[1:]==(0,0))
   self.assertEqual(card(n),expected);cases+=1
  self.assertEqual(cases,43200)
  self.assertEqual(evaluate(lesson(3599))["cards"][0]["successor"]["notation"],"01:00:00")
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b)))as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"changed_places"',z.read("worksheet.txt"));self.assertIn(b'"changed_places"',z.read("answer-key.txt"))
 def test_invalid(self):
  for n in (-1,43200,True,1.0,"12",None):
   with self.assertRaises(ValueError):evaluate(lesson(n))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-B","sixtyplace.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("sixtyplace.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
