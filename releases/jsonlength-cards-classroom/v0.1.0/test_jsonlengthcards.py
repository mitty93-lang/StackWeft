import io,json,tempfile,subprocess,sys,zipfile
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from jsonlengthcards import evaluate,bundle,sha,SCHEMA
def lesson(a,b):
 return json.dumps(dict(schema=SCHEMA,title="Invented",cards=[dict(id="x",a=a,b=b)])).encode()
def ref(a,b):
 # Independently spell each allowed JSON character and fixed layout.
 common={chr(34):'\\"',chr(92):'\\\\',chr(10):'\\n',chr(9):'\\t'}
 extra={"é":'\\u00e9',"Ω":'\\u03a9',"🟠":'\\ud83d\\udfe0'}
 def esc(s,ascii):
  return "".join(common.get(c,extra.get(c,c)if ascii else c)for c in s)
 def build(ascii):
  return '{\n  "a": "'+esc(a,ascii)+'",\n  "b": "'+esc(b,ascii)+'"\n}\n'
 n,p=build(False),build(True)
 return dict(a=a,b=b,raw_characters=len(a)+len(b),raw_utf8_bytes=len((a+b).encode()),native_literal=n,native_characters=len(n),native_utf8_bytes=len(n.encode()),ascii_literal=p,ascii_bytes=len(p.encode()),ascii_minus_native_bytes=len(p.encode())-len(n.encode()))
class JsonTests(TestCase):
 def test_source(self):
  p=Path("upstream/json-fragment.txt").read_bytes();self.assertEqual(sha(p),"c258c01c1e86dff1f6598c50a3b23bc0bd6a351453a4d08064a9563b638bba65")
  self.assertIn(p,Path("jsonlengthcards.py").read_bytes());self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","json-fragment.txt"})
 def test_oracle(self):
  alphabet='ABéΩ🟠 "\\\n\t';rows=[""]+[c for c in alphabet]+["".join(p)for p in product(alphabet,repeat=2)]
  count=0
  for a in rows:
   for b in [""]+list(alphabet):
    x=evaluate(lesson(a,b))["cards"][0];self.assertEqual({k:v for k,v in x.items()if k!="id"},ref(a,b));count+=1
  self.assertEqual(count,1221)
 def test_example(self):
  b=Path("EXAMPLE.json").read_bytes();self.assertEqual(bundle(b),Path("EXAMPLE-PACKET.zip").read_bytes())
  with zipfile.ZipFile(io.BytesIO(bundle(b))) as z:
   self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","report.json","lesson.json"})
   self.assertNotIn(b'"native_utf8_bytes"',z.read("worksheet.txt"));self.assertIn(b'"native_utf8_bytes"',z.read("answer-key.txt"))
 def test_invalid(self):
  for a,b in [("X","A"),("A"*13,""),(None,""),("A",1),("\r",""),("🚫","")]:
   with self.assertRaises(ValueError):evaluate(lesson(a,b))
  with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
 def test_cli(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/"x.zip";run=lambda *a:subprocess.run([sys.executable,"-OB","jsonlengthcards.py",*a],capture_output=True)
   self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0);self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
   self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2);self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,2)
   with mock.patch("jsonlengthcards.MAX_PACKET",16):
    with self.assertRaises(ValueError):bundle(Path("EXAMPLE.json").read_bytes())
