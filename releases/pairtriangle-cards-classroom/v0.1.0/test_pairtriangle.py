import io,json,tempfile,subprocess,sys,zipfile
from itertools import combinations,permutations
from pathlib import Path
from unittest import TestCase,mock
from pairtriangle import evaluate,bundle,sha,SCHEMA
def lesson(t,a,b):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",lower_triangle=t,first=a,second=b)])).encode()
class TriangleTests(TestCase):
 def test_source(self):
  p=Path("upstream/pair-fragment.py.txt").read_bytes();self.assertEqual(sha(p),"e3ef06832a2049cdfcedee4fa081beff2ec273dd76f8ebf8ff7091dea39c1c2b")
  self.assertIn(p,Path("pairtriangle.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"NOTICE","LICENSE","pair-fragment.py.txt"})
 def test_oracle(self):
  count=0
  for n in range(2,6):
   pairs=[(j,i) for i in range(1,n+1) for j in range(1,i)]
   self.assertEqual(set(pairs),set(combinations(range(1,n+1),2)))
   for seed in range(19):
    vals=[(seed+3*i)%19-9 for i in range(len(pairs))]
    d={frozenset(k):v for k,v in zip(pairs,vals)}
    t=[[d[frozenset((i,j))] for j in range(1,i)] for i in range(1,n+1)]
    matrix=[[d.get(frozenset((i,j))) for j in range(1,n+1)] for i in range(1,n+1)]
    for a,b in permutations(range(1,n+1),2):
     x=evaluate(lesson(t,a,b))["cards"][0]
     loc=next((i+1,j+1)for i,row in enumerate(t)for j,_ in enumerate(row)if frozenset((i+1,j+1))==frozenset((a,b)))
     expected=dict(id="x",size=n,lower_triangle=t,first=a,second=b,stored_row=loc[0],stored_column=loc[1],value=d[frozenset((a,b))],reverse_value=d[frozenset((b,a))],symmetric_table=matrix,stored_cells=len(d),expanded_off_diagonal_cells=n*(n-1),stored_sum=sum(d.values()),expanded_off_diagonal_sum=sum(d[frozenset((i,j))]for i,j in permutations(range(1,n+1),2)))
     self.assertEqual(x,expected);count+=1
  self.assertEqual(count,760)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b)))as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"symmetric_table"',z.read("worksheet.txt"));self.assertIn(b'"symmetric_table"',z.read("answer-key.txt"))
 def test_invalid(self):
  for t,a,b in [([[],[1]],1,1),([[],[1]],0,2),([[],[1]],1,3),([[],[10]],1,2),([[],[True]],1,2),([[],[1],[2]],1,2),([[]],1,2),([[],[1]],True,2)]:
   with self.assertRaises(ValueError):evaluate(lesson(t,a,b))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","pairtriangle.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("pairtriangle.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
