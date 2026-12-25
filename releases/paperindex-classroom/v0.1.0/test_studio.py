import unittest,subprocess,sys,tempfile,shutil,itertools,json,zipfile
from pathlib import Path
import studio as s
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def setUp(self):self.d=tempfile.TemporaryDirectory();self.p=Path(self.d.name);self.raw=(H/"examples/lesson.json").read_bytes();self.choice=(H/"examples/decisions.json").read_bytes()
 def tearDown(self):self.d.cleanup()
 def test_example(self):
  r=s.analyze(self.raw);self.assertEqual(r["title_collisions"],[["card-a","card-b"]]);x=s.approved(self.raw,self.choice);e=s.dec(x["edition.json"])
  self.assertEqual([t["records"] for t in e["topic_index"]],[["card-a","card-b"],["card-c"],["card-b","card-c"]]);self.assertNotIn(b"violet ribbon",x["index.html"])
 def test_reference(self):
  count=held=0
  for opt in itertools.product([None,["shapes"],["colors"],["shapes","numbers"]],repeat=4):
   d=s.dec(self.choice);d["choices"]=dict(zip(d["choices"],opt))
   if d["choices"]["card-a"] is None or d["choices"]["card-b"] is None:
    with self.assertRaises(ValueError):s.approved(self.raw,s.enc(d))
    held+=1;continue
   e=s.dec(s.approved(self.raw,s.enc(d))["edition.json"])
   for t in e["topic_index"]:self.assertEqual(t["records"],[k for k,v in d["choices"].items() if v is not None and t["id"] in v]);count+=1
  self.assertEqual((count,held),(432,112))
 def test_collision_retention_cli(self):
  cli=[sys.executable,"-OB",str(H/"studio.py")];src=H/"examples/lesson.json"
  for ids in [("card-a",),("card-b",),("card-a","card-b")]:
   d=s.dec(self.choice)
   for i in ids:d["choices"][i]=None
   f=self.p/"bad.json";f.write_bytes(s.enc(d));p=self.p/"bad.zip"
   r=subprocess.run(cli+["build",str(src),str(f),str(p)],capture_output=True)
   self.assertEqual(r.returncode,2);self.assertFalse(p.exists());self.assertIn(b"every member retained",r.stderr)
  d=s.dec(self.choice);d["choices"]["card-c"]=None;f=self.p/"ok.json";f.write_bytes(s.enc(d));p=self.p/"ok.zip"
  self.assertEqual(subprocess.run(cli+["build",str(src),str(f),str(p)],capture_output=True).returncode,0)
  with zipfile.ZipFile(p) as z:e=s.dec(z.read("edition.json"))
  self.assertEqual(e["omitted"],["card-c","card-d"]);self.assertEqual([x["id"] for x in e["records"]],["card-a","card-b"])
 def test_invalid(self):
  for change in [{"review_sha256":"0"*64},{"collisions":[]},{"choices":{"card-a":["shapes"]}}]:
   d=s.dec(self.choice);d.update(change)
   with self.assertRaises(ValueError):s.approved(self.raw,s.enc(d))
  d=s.dec(self.choice);d["choices"]["card-a"]=["shapes","shapes"]
  with self.assertRaises(ValueError):s.approved(self.raw,s.enc(d))
 def test_escape_and_root_manifest(self):
  x=s.dec(self.raw);x["title"]="<fiction>";x["papers"][2]["title"]="<script> counting squares";raw=s.enc(x)
  r=s.analyze(raw);d=s.dec(self.choice);d["review_sha256"]=s.sha(s.enc(r));v=s.approved(raw,s.enc(d))["index.html"]
  self.assertIn(b"&lt;fiction&gt;",v);self.assertIn(b"&lt;script&gt;",v);self.assertNotIn(b"<script>",v)
  q=self.p/"fresh";shutil.copytree(H,q);m=q/"SHA256SUMS";m.rename(q/"actual-manifest");m.symlink_to("actual-manifest")
  out=self.p/"symlink.zip";self.assertNotEqual(subprocess.run([sys.executable,"-OB",str(q/"package.py"),str(out)],capture_output=True).returncode,0);self.assertFalse(out.exists())
 def test_cli_and_guard(self):
  cli=[sys.executable,"-B",str(H/"studio.py")];src=H/"examples/lesson.json";dec=H/"examples/decisions.json";out=self.p/"edition.zip"
  def run(*a):return subprocess.run(cli+list(map(str,a)),capture_output=True)
  self.assertEqual(run("build",src,dec,out).returncode,0);self.assertEqual(run("verify",src,dec,out).returncode,0);self.assertEqual(run("build",src,dec,out).returncode,2);out.write_bytes(out.read_bytes()+b"x");self.assertEqual(run("verify",src,dec,out).returncode,2)
  d=self.p/"copy";shutil.copytree(H,d);m=d/"SHA256SUMS";m.write_bytes(b"".join(x for x in m.read_bytes().splitlines(keepends=True) if not x.endswith(b"  studio.py\n")))
  dest=self.p/"invalid.zip";self.assertNotEqual(subprocess.run([sys.executable,"-OB",str(d/"package.py"),str(dest)],capture_output=True).returncode,0);self.assertFalse(dest.exists())
if __name__=="__main__":unittest.main()
