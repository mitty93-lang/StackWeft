import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from coordinatecards import evaluate,bundle,sha,SCHEMA
def lesson(row,p):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",row=row,proposed=p)])).encode()
def ref(row,p):
 expected=[[j,x]for j,x in enumerate(row)if x];issues=[]
 for j,(i,v) in enumerate(p):
  bad=[];prev=p[j-1][0]if j else -1
  if i<0 or i>=len(row):bad.append("outside")
  elif i<=prev:bad.append("not_increasing")
  if not v:bad.append("zero_value")
  if bad:issues.append(dict(position=j+1,reasons=bad))
 if issues:r=diff=None;match=None
 else:
  mapping=dict(p);r=[mapping.get(i,0)for i in range(len(row))];diff=[i for i in range(len(row))if r[i]!=row[i]];match=not diff
 return dict(row=row,proposed=p,expected=expected,zero_indices=[i for i in range(len(row))if not row[i]],nonzero_count=len(expected),sum_values=sum(row),issues=issues,recovered=r,differing_indices=diff,exact_match=match)
class CoordinateTests(TestCase):
 def test_source(self):
  p=Path("upstream/order-fragment.txt").read_bytes();self.assertEqual(sha(p),"3aa986c485283a865b92043fa8044f51b0d34af2067f98210e7d2229543deef3")
  self.assertIn(p,Path("coordinatecards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","order-fragment.txt"})
 def test_oracle(self):
  n=0;opts=list(product(range(-1,4),range(3)))
  for row in product(range(3),repeat=3):
   for p in product(opts,repeat=2):
    row=list(row);p=[list(q)for q in p];x=evaluate(lesson(row,p))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(row,p));n+=1
  self.assertEqual(n,6075)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  for x in evaluate(b)["cards"]:self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(x["row"],x["proposed"]))
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"exact_match"',z.read("worksheet.txt"));self.assertIn(b'"exact_match"',z.read("answer-key.txt"))
 def test_invalid(self):
  for r,p in [([],[]),([True],[]),([6],[]),([0],[[9,1]]),([0],[[0,-1]]),([1],[[0]]),([0],[[0,1]]*9)]:
   with self.assertRaises(ValueError):evaluate(lesson(r,p))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","coordinatecards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("coordinatecards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
