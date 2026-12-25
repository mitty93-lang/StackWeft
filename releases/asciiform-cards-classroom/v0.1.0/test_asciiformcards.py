import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from asciiformcards import evaluate,bundle,sha,SCHEMA
FORMS={"A":("a","a"),"a":("a","a"),"é":("é","e\u0301"),"e\u0301":("e\u0301","e\u0301"),"ﬁ":("fi","fi"),"²":("²","2"),"①":("①","1"),"Ω":("ω","ω"),"🟠":("🟠","🟠")}
def lesson(v):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",marks=v)])).encode()
def pts(s):return ["U+"+format(ord(c),"04X")for c in s]
def ref(v):
 rows=[]
 for s in v:
  f,d=FORMS[s];a=[(i,c)for i,c in enumerate(d,1)if c in "Aabcdefghijklmnopqrstuvwxyz0123456789"]
  kept=[i for i,c in a];drop=[i for i in range(1,len(d)+1)if i not in kept];val="".join(c for i,c in a)
  rows.append(dict(mark=s,raw_codepoints=pts(s),folded_codepoints=pts(f),decomposed_codepoints=pts(d),kept_positions=kept,dropped_positions=drop,ascii_text=val,ascii_length=len(val),dropped_count=len(drop)))
 return dict(marks=rows,total_ascii=sum(len(v["ascii_text"])for v in rows),total_dropped=sum(len(v["dropped_positions"])for v in rows))
class FormTests(TestCase):
 def test_source(self):
  p=Path("upstream/form-fragment.txt").read_bytes();self.assertEqual(sha(p),"8fccd13ef8b2d2827d9a903b73e8e6dc951f6b1d6acacdf8f6ae82d2422fb3e6")
  self.assertIn(p,Path("asciiformcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","form-fragment.txt"})
 def test_oracle(self):
  n=0
  for k in range(4):
   for v in product(FORMS,repeat=k):
    v=list(v);x=evaluate(lesson(v))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(v));n+=1
  self.assertEqual(n,820)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"ascii_length"',z.read("worksheet.txt"));self.assertIn(b'"ascii_length"',z.read("answer-key.txt"))
 def test_invalid(self):
  for v in (None,["X"],["Aa"],[1],["A"]*13,["A\n"]):
   with self.assertRaises(ValueError):evaluate(lesson(v))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","asciiformcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("asciiformcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
