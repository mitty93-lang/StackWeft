import unittest,tempfile,subprocess,sys,csv,json,zipfile,io
from pathlib import Path
import localbatch as lb
from demo_workflow import cmd
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_export(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);db=root/"w.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());fs={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
   cmd(db,"init");inputs=[]
   for m,files in fs.items():
    cmd(db,"register",m,"published",d/"models"/(m+"-published"),"--pin",pins[m+"-published"]);cmd(db,"promote",m,"published");entries=[]
    for f in files:
     (root/f.name).write_bytes(f.read_bytes());entries.append({"name":f.name,"format":"native-json","sha256":lb.digest(f.read_bytes())})
    inputs.append({"model":m,"version":"published","model_pin":pins[m+"-published"],"files":entries})
   plan=root/"plan.json";raw=lb.enc({"schema":"stackweft.bulk-files.v1","batch":"export","inputs":inputs});plan.write_bytes(raw)
   r=subprocess.run([sys.executable,"-B",str(H/"bulk_files.py"),str(db),str(root),str(plan),"--pin",lb.digest(raw)],capture_output=True,check=True,timeout=60);result=root/"result.json";result.write_bytes(r.stdout);pin=lb.digest(r.stdout);out=root/"export.zip"
   def cli(o,pin2=pin):return subprocess.run([sys.executable,"-B",str(H/"bulk_result_bundle.py"),str(result),str(o),"--pin",pin2],capture_output=True,timeout=60)
   self.assertEqual(cli(out,"0"*64).returncode,2)
   x=cli(out);self.assertEqual(x.returncode,0,x.stderr);z=json.loads(x.stdout);self.assertEqual(z["rows"],4213)
   original=json.loads(r.stdout);models={m["model"]:m["result"] for m in original["native_result"]["models"]}
   with zipfile.ZipFile(out) as arc:
    for q in z["datasets"]:
     a=arc.read(q["csv"]);b=arc.read(q["jsonl"]);self.assertEqual(lb.digest(a),q["csv_sha256"]);self.assertEqual(lb.digest(b),q["jsonl_sha256"])
     m=models[q["model"]];field="predictions" if "predictions"in m else "rows";start=q["first_model_row"]-1
     self.assertEqual([json.loads(x) for x in b.splitlines()],m[field][start:start+q["rows"]])
     self.assertEqual(len(list(csv.DictReader(io.StringIO(a.decode())))),q["rows"])
   other=root/"again.zip";self.assertEqual(cli(other).returncode,0);self.assertEqual(out.read_bytes(),other.read_bytes());self.assertEqual(cli(out).returncode,2)
   original["datasets"][0]["rows"]-=1;bad=lb.enc(original);result.write_bytes(bad);self.assertEqual(cli(root/"bad.zip",lb.digest(bad)).returncode,2)
   (H/"BULK-EXPORT-RESULT.json").write_bytes(lb.enc({"rows":4213,"datasets":5,"exact_native_jsonl":True,"csv_counts":True,"repeat_deterministic":True,"wrong_pin_and_incomplete_mapping_rejected":True}))
if __name__=="__main__":unittest.main()
