import unittest,subprocess,sys,tempfile,shutil,itertools,json
from pathlib import Path
import studio as s
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=Path(self.d.name);self.raw=(H/"examples/lesson.json").read_bytes()
 def tearDown(self):self.d.cleanup()
 def test_example(self):
  r=s.analyze(self.raw);v=r["results"];self.assertEqual(v[0]["phrase_matches"],["a","c"]);self.assertEqual(v[1]["all_matches"],["a","c"]);self.assertEqual(v[1]["phrase_matches"],["c"]);self.assertEqual(v[3]["any_matches"],["a","d"]);self.assertEqual(v[3]["all_matches"],[])
 def test_reference(self):
  count=0
  for a in range(1,6):
   for b in range(1,4):
    for t,q in itertools.product(itertools.product(["blue","red"],repeat=a),itertools.product(["blue","red"],repeat=b)):
     r=s.classify(list(t),list(q));want=[i+1 for i in range(len(t)) if tuple(t[i:i+len(q)])==q]
     self.assertEqual(r["phrase_starts"],want);self.assertEqual(r["any"],bool(set(t)&set(q)));self.assertEqual(r["all"],all(t.count(w)>=q.count(w) for w in q));self.assertEqual(r["positions"],{w:[i+1 for i,x in enumerate(t) if x==w] for w in set(q)});count+=4
  self.assertEqual(count,3472)
 def test_invalid_escape(self):
  x=s.dec(self.raw);x["title"]="<fiction>";v=s.evaluate(s.enc(x));self.assertIn(b"&lt;fiction&gt;",v["worksheet.html"]);self.assertNotIn(b"<fiction>",v["worksheet.html"])
  x["queries"][0]["query"]="the and"
  with self.assertRaises(ValueError):s.analyze(s.enc(x))
  with self.assertRaises(ValueError):s.analyze(b'{"title":"a","title":"b"}')
 def test_cli_guard(self):
  cli=[sys.executable,"-OB",str(H/"studio.py")];src=H/"examples/lesson.json";out=self.p/"lesson.zip"
  def run(*a):return subprocess.run(cli+list(map(str,a)),capture_output=True)
  self.assertEqual(run("build",src,out).returncode,0);self.assertEqual(run("verify",src,out).returncode,0);self.assertEqual(run("build",src,out).returncode,2);out.write_bytes(out.read_bytes()+b"x");self.assertEqual(run("verify",src,out).returncode,2)
  d=self.p/"copy";shutil.copytree(H,d);m=d/"SHA256SUMS";orig=m.read_bytes();m.write_bytes(b"".join(x for x in orig.splitlines(keepends=True) if not x.endswith(b"  studio.py\n")));dest=self.p/"bad.zip";c=[sys.executable,"-OB",str(d/"package.py"),str(dest)];self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertFalse(dest.exists())
  m.unlink();f=d/"saved";f.write_bytes(orig);m.symlink_to(f);self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertFalse(dest.exists())
if __name__=="__main__":unittest.main()
