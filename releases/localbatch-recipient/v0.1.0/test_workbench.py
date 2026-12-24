import argparse,hashlib,io,json,os,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
import workbench as w
PACKET=None;PIN=None
def pack(files):
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w",compression=zipfile.ZIP_DEFLATED)as z:
  for k,v in files.items():z.writestr(k,v)
 return b.getvalue()
def unpack(raw):
 with zipfile.ZipFile(io.BytesIO(raw))as z:return {n:z.read(n)for n in z.namelist()}
def save_packet(path,files):
 files["SHA256SUMS"]=w.sums(files);b=pack(files);path.write_bytes(b);return w.digest(b)
class TestRecipient(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.q=w.load_packet(PACKET,PIN);cls.raw=PACKET.read_bytes();cls.outer=unpack(cls.raw)
 def test_independent_all_rows(self):
  nested=unpack(self.outer["aligned-results.zip"]);m=json.loads(nested["manifest.json"])
  checked=0
  for d in m["datasets"]:
   expected=[json.loads(x)for x in nested[d["jsonl"]].splitlines()]
   actual=self.q["datasets"][d["source_name"]]
   self.assertEqual(actual["rows"],expected);self.assertEqual(actual["descriptor"]["first_model_row"],d["first_model_row"]);checked+=len(expected)
  self.assertEqual(checked,4213);self.assertEqual(len(self.q["ordered"]),5)
  self.assertEqual(self.q["datasets"]["sparseloom-batch.json"]["rows"][0]["class"],"8")
  self.assertEqual(self.q["datasets"]["weightvault-batch-4.json"]["rows"][-1],{"historical_reference_reactions":83.0})
 def test_native_cli_reopen_and_export(self):
  with tempfile.TemporaryDirectory()as t:
   t=Path(t);s=t/"selection.json";a=t/"review.zip";b=t/"second.zip"
   def cli(*args,expected=0):
    r=subprocess.run([sys.executable,"-B",str(Path(w.__file__)),*map(str,args)],capture_output=True,text=True);self.assertEqual(r.returncode,expected,r.stderr);return json.loads(r.stdout)if expected==0 else None
   base=[PACKET,"--pin",PIN];overview=cli("summary",*base);self.assertEqual(overview["rows"],4213)
   selected=cli("rows",*base,"weightvault-batch-4.json",975,976);self.assertEqual([r["model_row"]for r in selected["rows"]],[3975,3976])
   p=cli("prepare",*base,s,"--pick","weightvault-batch-4.json:975:976:deferred","--pick","sparseloom-batch.json:1:3:flagged");self.assertEqual(p["selected_rows"],5)
   args=[*base,s,"--selection-pin",p["selection_sha256"]];r=cli("export",*args,a);self.assertEqual(r["tags"],{"deferred":2,"flagged":3,"reviewed":0})
   cli("export",*args,b);self.assertEqual(a.read_bytes(),b.read_bytes());self.assertTrue(cli("verify",*args,a)["verified"])
   self.assertEqual(set(unpack(a.read_bytes())),{"receipt.json","selection.json","rows.csv","rows.jsonl","review.html","SHA256SUMS"})
   result=[json.loads(x)for x in unpack(a.read_bytes())["rows.jsonl"].splitlines()];self.assertEqual([x["source_row"]for x in result],[1,2,3,975,976]);self.assertEqual(result[-1]["model_row"],3976);self.assertEqual(result[0]["result"],self.q["datasets"]["sparseloom-batch.json"]["rows"][0])
   cli("export",*args,a,expected=2);a.write_bytes(a.read_bytes()+b"altered");cli("verify",*args,a,expected=2)
 def test_wrong_external_pins(self):
  with self.assertRaisesRegex(ValueError,"independent delivery"):w.load_packet(PACKET,"0"*64)
  with self.assertRaisesRegex(ValueError,"selection SHA"):w.build_review(self.q,b"{}", "0"*64)
 def test_rehashed_aligned_data_tamper(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"forged.zip";f=dict(self.outer);inner=unpack(f["aligned-results.zip"])
   n="dataset-001.jsonl";rows=inner[n].splitlines();r=json.loads(rows[0]);r["class"]="9";rows[0]=w.compact(r).encode();inner[n]=b"\n".join(rows)+b"\n"
   manifest=json.loads(inner["manifest.json"]);manifest["datasets"][0]["jsonl_sha256"]=w.digest(inner[n]);inner["manifest.json"]=w.enc(manifest);f["aligned-results.zip"]=pack(inner)
   receipt=json.loads(f["delivery-receipt.json"]);receipt["aligned_bundle_sha256"]=w.digest(f["aligned-results.zip"]);f["delivery-receipt.json"]=w.enc(receipt)
   forged=save_packet(p,f)
   with self.assertRaisesRegex(ValueError,"aligned row"):w.load_packet(p,forged)
 def test_rehashed_source_provenance_tamper(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"forged.zip";f=dict(self.outer);inner=unpack(f["aligned-results.zip"]);manifest=json.loads(inner["manifest.json"]);manifest["datasets"][4]["first_model_row"]=1;inner["manifest.json"]=w.enc(manifest);f["aligned-results.zip"]=pack(inner);r=json.loads(f["delivery-receipt.json"]);r["aligned_bundle_sha256"]=w.digest(f["aligned-results.zip"]);f["delivery-receipt.json"]=w.enc(r)
   forged=save_packet(p,f)
   with self.assertRaisesRegex(ValueError,"aligned row"):w.load_packet(p,forged)
 def test_duplicate_extraneous_or_unsafe_archive(self):
  with tempfile.TemporaryDirectory()as t:
   p=Path(t)/"bad.zip";f=dict(self.outer);f["unexpected.model"]=b"opaque";forged=save_packet(p,f)
   with self.assertRaisesRegex(ValueError,"member set"):w.load_packet(p,forged)
   f=dict(self.outer);f["../outside"]=b"x";forged=save_packet(p,f)
   with self.assertRaises(ValueError):w.load_packet(p,forged)
   b=io.BytesIO()
   with zipfile.ZipFile(b,"w")as z:
    import warnings
    with warnings.catch_warnings():
     warnings.simplefilter("ignore")
     for k,v in self.outer.items():z.writestr(k,v)
     z.writestr("README.md",b"duplicate")
   p.write_bytes(b.getvalue())
   with self.assertRaisesRegex(ValueError,"duplicate"):w.load_packet(p,w.digest(b.getvalue()))
 def test_bad_selection_no_apply(self):
  item={"source_name":"sparseloom-batch.json","first":1,"last":3,"tag":"flagged"};spec={"schema":"stackweft.recipient-selection.v1","delivery_sha256":PIN,"items":[item]}
  self.assertEqual(len(w.selection(self.q,spec)),3)
  for items in [[item,item],[item|{"first":0}],[item|{"first":True}],[item|{"last":238}],[item|{"tag":"auto-approve"}],[item|{"source_name":"missing"}]]:
   with self.assertRaises(ValueError):w.selection(self.q,spec|{"items":items})
  with self.assertRaises(ValueError):w.selection(self.q,spec|{"delivery_sha256":"0"*64})
  with self.assertRaisesRegex(ValueError,"duplicate"):w.strict(b'{"schema":"A","schema":"B"}')
def main():
 global PACKET,PIN
 p=argparse.ArgumentParser();p.add_argument("packet",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();PACKET=a.packet.resolve();PIN=a.pin
 result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestRecipient));return 0 if result.wasSuccessful()else 1
if __name__=="__main__":raise SystemExit(main())
