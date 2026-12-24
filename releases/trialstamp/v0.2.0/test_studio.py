import base64,hashlib,io,json,re,subprocess,sys,tempfile,unittest,urllib.request,urllib.parse,urllib.error,zipfile
from pathlib import Path
from studio import Studio,Conflict,Invalid,ROOT
class TestStudio(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/"store.sqlite";self.s=Studio(self.db)
 def run_new(self):
  e=self.s.experiment("new");return self.s.start(e,"run")
 def test_demo_archive(self):
  e=self.s.demo();s=Studio(self.db);self.assertEqual(s.compare(1,"heldout",2,"heldout")["right_minus_left"],-0.00330249)
  state=s.snapshot();self.assertEqual(len(state["runs"]),2);self.assertEqual(state["aliases"][0]["version"],2)
  a=s.export(e);self.assertEqual(a,s.export(e))
  with zipfile.ZipFile(io.BytesIO(a)) as z:
   for l in z.read("SHA256SUMS").decode().splitlines():
    h,n=l.split("  ");self.assertEqual(hashlib.sha256(z.read(n)).hexdigest(),h)
   self.assertEqual(z.read("artifacts/2/weights.json"),(ROOT/"legacy/verified-run/weights.json").read_bytes())
 def test_params_metrics_atomic(self):
  r=self.run_new();self.s.log(r,0,{"lr":0.1},[{"key":"loss","step":0,"value":2}],{"batch":"fixed"})
  with self.assertRaises(Conflict):self.s.log(r,1,{"lr":0.2},[{"key":"loss","step":1,"value":1}])
  self.s.log(r,1,{"lr":0.1},[{"key":"loss","step":1,"value":1}])
  with self.assertRaises(Conflict):self.s.log(r,2,metrics=[{"key":"loss","step":1,"value":5}])
  self.assertEqual(len(self.s.snapshot()["runs"][0]["metrics"]),2)
 def test_stale_and_finish(self):
  r=self.run_new();self.s.log(r,0,tags={"k":"v"})
  with self.assertRaises(Conflict):self.s.finish(r,0)
  self.s.finish(r,1,"failed")
  with self.assertRaises(Conflict):self.s.log(r,2,params={"x":1})
  with self.assertRaises(Invalid):self.s.register("model",r,"x")
 def test_receipt_mismatch(self):
  r=self.run_new();self.s.artifact(r,0,"model.json",base64.b64encode(b"{}").decode())
  q=json.loads((ROOT/"legacy/verified-run/ridge-receipt.json").read_bytes())
  with self.assertRaises(Invalid):self.s.evidence(r,1,"e","model.json",q)
  with self.assertRaises(Invalid):self.s.artifact(r,1,"payload.pkl",base64.b64encode(b"{}").decode())
 def test_alias_cas(self):
  self.s.demo();self.s.alias("forest-area","reviewed",1,1)
  with self.assertRaises(Conflict):self.s.alias("forest-area","reviewed",2,1)
  self.assertEqual(self.s.snapshot()["aliases"][0]["version"],1)
 def test_contract(self):
  self.s.demo();r=self.s.start(1,"other");b=(ROOT/"legacy/verified-run/weights.json").read_bytes();self.s.artifact(r,0,"weights.json",base64.b64encode(b).decode())
  from legacy import trialstamp
  q=json.loads((ROOT/"legacy/verified-run/ridge-receipt.json").read_bytes());m=q["measurement"];m["unit"]="other"
  self.s.evidence(r,1,"heldout","weights.json",trialstamp.make(b,m))
  with self.assertRaises(ValueError):self.s.compare(1,"heldout",r,"heldout")
 def test_search_escape(self):
  self.s.experiment("<script>text</script>");self.s.start(1,"choice");self.assertEqual(len(self.s.snapshot("cho")["runs"]),1)
  from studio import htmlpage
  self.assertNotIn(b"<script>",htmlpage(self.s,"token"))
 def test_cli(self):
  p=Path(self.tmp.name)/"args.json";p.write_text("{}")
  call=lambda *a:subprocess.check_output([sys.executable,str(ROOT/"studio.py"),"--db",str(self.db),*a],text=True)
  self.assertEqual(json.loads(call("action","demo",str(p))),1)
  z=Path(self.tmp.name)/"export.zip";self.assertTrue(json.loads(call("export","1",str(z)))["bytes"]>0)
  self.assertTrue(z.exists())
 def test_http_native(self):
  proc=subprocess.Popen([sys.executable,str(ROOT/"studio.py"),"--db",str(self.db),"serve","--port","0"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  try:
   proc.stdout.readline();url=proc.stdout.readline().strip()
   raw=urllib.request.urlopen(url).read().decode();token=re.search('name="token" value="([^"]+)',raw)[1]
   def post(action,values,valid=True):
    req=urllib.request.Request(url,data=urllib.parse.urlencode({"token":token if valid else "bad","action":action,**values}).encode(),headers={"Origin":url,"Content-Type":"application/x-www-form-urlencoded"})
    return urllib.request.urlopen(req).read()
   with self.assertRaises(urllib.error.HTTPError):post("demo",{},False)
   page=post("demo",{});self.assertIn(b"Run #2",page);self.assertIn(b"reviewed",page)
   page=post("compare",{"left":1,"left_receipt":"heldout","right":2,"right_receipt":"heldout"})
   self.assertIn(b"-0.00330249",page)
   with zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(url+"/export?experiment=1").read())) as z:self.assertIn("experiment.json",z.namelist())
  finally:proc.terminate();proc.wait(timeout=5);proc.stdout.close();proc.stderr.close()
if __name__=="__main__":unittest.main()
