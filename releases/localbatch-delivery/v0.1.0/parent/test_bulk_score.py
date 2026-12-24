import unittest,tempfile,subprocess,sys,json
from pathlib import Path
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_bulk_and_atomic_replay(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);db=root/"w.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());fs={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
   cmd(db,"init");inputs=[]
   for m,files in fs.items():
    for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
    cmd(db,"promote",m,"published")
    inputs.append({"model":m,"version":"published","model_pin":pins[m+"-published"],"rows":[r for f in files for r in lb.decode(f.read_bytes())["rows"]]})
   source=root/"bulk.json";doc={"schema":"stackweft.bulk-score.v1","batch":"demo","inputs":inputs};data=lb.enc(doc);source.write_bytes(data)
   def call(pin=lb.digest(data)):return subprocess.run([sys.executable,"-B",str(H/"bulk_score.py"),str(db),str(source),"--pin",pin],capture_output=True,timeout=60)
   self.assertEqual(call("0"*64).returncode,2)
   c=lb.open_db(db);c.execute("CREATE TRIGGER fail_group BEFORE UPDATE ON job WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'fault'); END");c.close()
   self.assertEqual(call().returncode,2);c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],0);c.execute("DROP TRIGGER fail_group");c.close()
   r=call();self.assertEqual(r.returncode,0,r.stderr);out=json.loads(r.stdout);self.assertEqual(out["rows"],4213)
   for row in out["models"]:
    m=row["model"];field="predictions" if m=="sparseloom" else "rows";expected=[]
    for f in fs[m]:expected.extend(native(m,d/"models"/(m+"-published"),f,root)[field])
    self.assertEqual(row["result"][field],expected);self.assertEqual(row["result_sha256"],lb.digest(lb.enc(row["result"])))
   for m in fs:cmd(db,"promote",m,"comparison")
   self.assertEqual(call().stdout,r.stdout)
   doc["batch"]="brand-new";bad=lb.enc(doc);source.write_bytes(bad)
   self.assertEqual(call(lb.digest(bad)).returncode,2)
   c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],5);c.close()
   (H/"BULK-RESULT.json").write_bytes(lb.enc({"rows":4213,"chunks":5,"native_reference_exact":True,"atomic_fault_rollback":True,"replay_after_switch":True,"wrong_pin_and_stale_version_rejected":True,"model_result_hashes":{x["model"]:x["result_sha256"] for x in out["models"]}}))
if __name__=="__main__":unittest.main()
