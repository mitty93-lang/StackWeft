import unittest,subprocess,sys,tempfile,shutil,itertools,json
from pathlib import Path
import studio as s
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=Path(self.d.name);self.raw=(H/"examples/lesson.json").read_bytes()
 def tearDown(self):self.d.cleanup()
 def test_example(self):
  r=s.analyze(self.raw);self.assertEqual((r["before_count"],r["after_count"],r["union_count"]),(7,7,11));self.assertEqual([r["parts"][k]["count"] for k in ("shared","before-only","after-only","neither")],[3,4,4,1]);self.assertEqual(r["parts"]["shared"]["blank_count"],2)
 def test_reference(self):
  rects=[[x,y,u,v]for x in range(3)for y in range(3)for u in range(x+1,4)for v in range(y+1,4)]
  count=0
  for a,b in itertools.product(rects,repeat=2):
   expected={(i,j)for i in range(3)for j in range(3)if any(x<=i<u and y<=j<v for x,y,u,v in [a,b])}
   self.assertEqual(s.rectangle_union(3,3,[a,b]),expected);count+=1
  self.assertEqual(count,1296);self.assertEqual(s.rectangle_union(3,3,[]),set())
 def test_invalid(self):
  for bad in [[[0,0,9,1]],[[0,0,0,1]],[[False,0,1,1]],["text"]]:
   x=s.dec(self.raw);x["before"]=bad
   with self.assertRaises(ValueError):s.analyze(s.enc(x))
  x=s.dec(self.raw);x["tiles"][0][0]="actual"
  with self.assertRaises(ValueError):s.analyze(s.enc(x))
  with self.assertRaises(ValueError):s.analyze(b'{"title":"a","title":"b"}')
 def test_cli_guard(self):
  cli=[sys.executable,"-OB",str(H/"studio.py")];src=H/"examples/lesson.json";out=self.p/"lesson.zip"
  def run(*a):return subprocess.run(cli+list(map(str,a)),capture_output=True)
  self.assertEqual(run("build",src,out).returncode,0);self.assertEqual(run("verify",src,out).returncode,0);self.assertEqual(run("build",src,out).returncode,2);out.write_bytes(out.read_bytes()+b"x");self.assertEqual(run("verify",src,out).returncode,2)
  d=self.p/"copy";shutil.copytree(H,d);m=d/"SHA256SUMS";orig=m.read_bytes();m.write_bytes(b"".join(x for x in orig.splitlines(keepends=True) if not x.endswith(b"  studio.py\n")));dest=self.p/"bad.zip";c=[sys.executable,"-OB",str(d/"package.py"),str(dest)];self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertFalse(dest.exists())
  m.unlink();f=d/"saved";f.write_bytes(orig);m.symlink_to(f);self.assertNotEqual(subprocess.run(c,capture_output=True).returncode,0);self.assertFalse(dest.exists())
if __name__=="__main__":unittest.main()
