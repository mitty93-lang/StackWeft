import base64, hashlib, io, json, os, subprocess, sys, tempfile, unittest, urllib.request, urllib.error, zipfile
from pathlib import Path
from platform_app import Workspace, Invalid, Conflict
from package_release import pack, APPROVED
ROOT=Path(__file__).parent
PNG=base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRfkAAAAASUVORK5CYII=")
class TestPlatform(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/"test.db";self.w=Workspace(self.db);self.p=self.w.create("Sentiment","text",["positive","negative"])
 def add(self):self.w.import_rows(self.p,[{"id":"a","data":{"text":"Excellent."}},{"id":"b","text":"Poor."}])
 def test_projects(self):
  self.assertEqual(self.w.projects()[0]["counts"]["pending"],0)
  with self.assertRaises(Conflict):self.w.create("Sentiment","text",["x","y"])
  with self.assertRaises(Invalid):self.w.create("other","text",["x","x"])
 def test_import_atomic(self):
  self.add()
  with self.assertRaises(Conflict):self.w.import_rows(self.p,[{"id":"c","text":"C"},{"id":"a","text":"D"}])
  self.assertEqual(self.w.tasks(self.p)["total"],2)
 def test_revision_lifecycle(self):
  self.add();self.w.act(self.p,1,0,"skip");self.w.act(self.p,1,1,"label",["positive"]);self.w.act(self.p,1,2,"review");self.w.act(self.p,1,3,"label",["negative"]);self.w.act(self.p,1,4,"review")
  with self.assertRaises(Conflict):self.w.act(self.p,1,0,"skip")
  self.assertEqual([r["action"] for r in self.w.history(self.p,1)],["skip","label","review","label","review"])
  self.assertEqual(Workspace(self.db).tasks(self.p,"reviewed")["tasks"][0]["choices"],["negative"])
 def test_complete(self):
  self.add()
  with self.assertRaises(Conflict):self.w.export(self.p,True)
  for i,v in [(1,"positive"),(2,"negative")]:self.w.act(self.p,i,0,"label",[v]);self.w.act(self.p,i,1,"review")
  b=self.w.export(self.p,True);self.assertEqual(b,self.w.export(self.p,True))
  with zipfile.ZipFile(io.BytesIO(b)) as z:
   for line in z.read("SHA256SUMS").decode().splitlines():
    h,n=line.split("  ");self.assertEqual(hashlib.sha256(z.read(n)).hexdigest(),h)
   self.assertEqual(len(json.loads(z.read("label-studio-tasks.json"))),2)
 def test_image_multi(self):
  p=self.w.create("Colors","image",["bright","square"],True)
  self.w.import_rows(p,[{"id":"pixel","name":"pixel.png","image_base64":base64.b64encode(PNG).decode()}])
  self.assertEqual(self.w.asset(p,1),("image/png",PNG))
  self.w.act(p,1,0,"label",["square","bright"]);self.w.act(p,1,1,"review")
  with zipfile.ZipFile(io.BytesIO(self.w.export(p,True))) as z:self.assertEqual(z.read("assets/1.png"),PNG)
  with self.assertRaises(Invalid):self.w.import_rows(p,[{"image_base64":base64.b64encode(b"<svg/>").decode()}])
 def test_scope(self):
  self.add();p=self.w.create("Different","text",["a","b"])
  with self.assertRaises(Invalid):self.w.act(p,1,0,"label",["a"])
  with self.assertRaises(Invalid):self.w.act(self.p,1,0,"label",["positive","negative"])
  with self.assertRaises(Invalid):self.w.act(self.p,1,0,"review")
 def test_csv_literal(self):
  self.w.import_rows(self.p,[{"id":"=cmd","text":"=1+1"}]);b=self.w.export(self.p,fmt="csv");self.assertIn(b"'=1+1",b)
 def test_reopen(self):
  self.add();self.w.act(self.p,1,0,"label",["positive"]);self.w.act(self.p,1,1,"reopen")
  self.assertEqual(self.w.tasks(self.p,"pending")["tasks"][0]["choices"],[])
 def test_native_cli(self):
  def call(*args):return subprocess.check_output([sys.executable,str(ROOT/"platform_app.py"),"--db",str(self.db),*args],text=True)
  self.assertEqual(json.loads(call("create","Another","image","a","b")),2)
  self.assertEqual(len(json.loads(call("projects"))),2)
 def test_http_workflow(self):
  import re
  proc=subprocess.Popen([sys.executable,str(ROOT/"platform_app.py"),"--db",str(self.db),"serve","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   proc.stdout.readline();base=proc.stdout.readline().strip()
   if not base.startswith("http"):self.fail("Server not available")
   page=urllib.request.urlopen(base).read().decode();token=re.search('name="workspace-token" content="([^"]+)',page)[1]
   self.assertIn("LabelRelay Platform",page);self.assertIn(b"async function refresh",urllib.request.urlopen(base+"/app.js").read())
   def post(path,d,valid=True):
    req=urllib.request.Request(base+path,data=json.dumps(d).encode(),headers={"Content-Type":"application/json","Origin":base,"X-Workspace-Token":token if valid else "invalid"})
    return json.loads(urllib.request.urlopen(req).read())
   with self.assertRaises(urllib.error.HTTPError):post("/api/create",{"name":"No","kind":"text","labels":["a","b"]},False)
   p=post("/api/create",{"name":"Browser","kind":"text","labels":["fruit","other"]})["id"]
   post("/api/import",{"project":p,"rows":[{"id":"one","text":"Apple"}]})
   t=json.loads(urllib.request.urlopen(base+f"/api/tasks?project={p}").read())["tasks"][0]
   post("/api/action",{"project":p,"task":t["id"],"revision":0,"action":"label","choices":["fruit"]})
   post("/api/action",{"project":p,"task":t["id"],"revision":1,"action":"review"})
   with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(base+f"/api/export?project={p}&complete=1").read())) as z:self.assertIn("workspace.json",z.namelist())
  finally:
   proc.terminate();proc.wait(timeout=5);proc.stdout.close();proc.stderr.close()
class TestReleasePackaging(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  for n in APPROVED:
   p=self.root/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(("fixture:"+n).encode())
  self.manifest=self.root/"SHA256SUMS"
  self.manifest.write_text("".join(f"{hashlib.sha256((self.root/n).read_bytes()).hexdigest()}  {n}\n" for n in sorted(APPROVED)))
 def test_fixed_allowlist_excludes_private_files(self):
  for n in ("secret.json","user-image.png","db.sqlite-wal","db.sqlite-shm","private.zip","private.txt"):
   (self.root/n).write_bytes(b"SECRET")
  before=self.manifest.read_bytes();dest=self.root/"release.zip";pack(self.root,dest)
  with zipfile.ZipFile(dest) as z:
   self.assertEqual(set(z.namelist()),set(APPROVED)|{"SHA256SUMS"})
   self.assertTrue(all(b"SECRET" not in z.read(n) for n in z.namelist()))
  self.assertEqual(self.manifest.read_bytes(),before)
 def test_exclusive_output_and_determinism(self):
  dest=self.root/"one.zip";pack(self.root,dest);prior=dest.read_bytes()
  with self.assertRaises(FileExistsError):pack(self.root,dest)
  self.assertEqual(dest.read_bytes(),prior)
  other=self.root/"two.zip";pack(self.root,other);self.assertEqual(other.read_bytes(),prior)
 def test_manifest_rejects_unapproved_entry_and_changed_bytes(self):
  dest=self.root/"output.zip";prior=self.manifest.read_bytes()
  self.manifest.write_bytes(prior+b"0"*64+b"  secret.json\n")
  with self.assertRaises(ValueError):pack(self.root,dest)
  self.assertFalse(dest.exists());self.manifest.write_bytes(prior)
  (self.root/"README.md").write_bytes(b"changed")
  with self.assertRaises(ValueError):pack(self.root,dest)
  self.assertFalse(dest.exists())
if __name__=="__main__":unittest.main()
