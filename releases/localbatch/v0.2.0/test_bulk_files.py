import unittest,tempfile,subprocess,sys,csv,json
from pathlib import Path
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_mixed_files_native(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);db=root/"w.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());fs={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
   cmd(db,"init");inputs=[]
   for m,files in fs.items():
    cmd(db,"register",m,"published",d/"models"/(m+"-published"),"--pin",pins[m+"-published"]);cmd(db,"promote",m,"published")
    entries=[]
    if m=="sparseloom":
     f=root/"sparse.json";f.write_bytes(files[0].read_bytes());entries.append({"name":f.name,"format":"native-json","sha256":lb.digest(f.read_bytes())})
    else:
     f=root/"weight.csv"
     with f.open("w",newline="",encoding="utf-8") as h:
      wr=csv.writer(h);wr.writerow(["type","hour","weekend"])
      for path in files:
       for row in lb.decode(path.read_bytes())["rows"]:wr.writerow([row["type"],row["hour"],str(row["weekend"]).lower()])
     entries.append({"name":f.name,"format":"weightvault-csv","sha256":lb.digest(f.read_bytes())})
    inputs.append({"model":m,"version":"published","model_pin":pins[m+"-published"],"files":entries})
   plan=root/"manifest.json";doc={"schema":"stackweft.bulk-files.v1","batch":"dataset","inputs":inputs}
   def call(d2):
    raw=lb.enc(d2);plan.write_bytes(raw)
    return subprocess.run([sys.executable,"-B",str(H/"bulk_files.py"),str(db),str(root),str(plan),"--pin",lb.digest(raw)],capture_output=True,timeout=60)
   import copy
   bad=copy.deepcopy(doc);bad["inputs"][1]["files"][0]["sha256"]="0"*64;self.assertEqual(call(bad).returncode,2)
   bad=copy.deepcopy(doc);bad["inputs"][1]["files"][0]["name"]="../weight.csv";self.assertEqual(call(bad).returncode,2)
   c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],0);c.close()
   r=call(doc);self.assertEqual(r.returncode,0,r.stderr);z=json.loads(r.stdout);self.assertEqual(z["native_result"]["rows"],4213)
   for row in z["native_result"]["models"]:
    m=row["model"];field="predictions" if m=="sparseloom" else "rows";expected=[]
    for f in fs[m]:expected.extend(native(m,d/"models"/(m+"-published"),f,root)[field])
    self.assertEqual(row["result"][field],expected)
   self.assertEqual(call(doc).stdout,r.stdout)
   file=root/"weight.csv";old=file.read_bytes();file.write_bytes(old+b"photo,invalid,false\n")
   self.assertEqual(call(doc).returncode,2)
   bad=copy.deepcopy(doc);bad["inputs"][1]["files"][0]["sha256"]=lb.digest(file.read_bytes());self.assertEqual(call(bad).returncode,2)
   c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],5);c.close()
   (H/"BULK-FILES-RESULT.json").write_bytes(lb.enc({"rows":4213,"dataset_formats":["native-json","weightvault-csv"],"native_exact":True,"malformed_changed_and_unsafe_inputs_rejected":True,"replay_byte_exact":True}))
if __name__=="__main__":unittest.main()
