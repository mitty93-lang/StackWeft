import json,unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
import group_submit as gs
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_complete_native_export(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"test.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes())
      files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      packet=root/"packet.json";jobs=[];refs={}
      cmd(db,"init")
      for model,batches in files.items():
        for version in ("published","comparison"):cmd(db,"register",model,version,d/"models"/f"{model}-{version}","--pin",pins[f"{model}-{version}"])
        cmd(db,"promote",model,"published")
        for i,f in enumerate(batches):
          j=f"{model}-{i}";jobs.append({"job":j,"model":model,"input":lb.decode(f.read_bytes())});refs[j]=f
      raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});packet.write_bytes(raw);pin=lb.digest(raw)
      c=lb.open_db(db);receipt=gs.submit(c,raw,pin);c.close();rp=lb.digest(lb.enc(receipt))
      def run(p=pin,r=rp):return subprocess.run([sys.executable,"-B",str(H/"group_export.py"),str(db),str(packet),"--pin",p,"--receipt-pin",r],capture_output=True,timeout=60)
      def reject(r):self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
      reject(run());reject(run("0"*64));reject(run(pin,"0"*64))
      for j in jobs[:-1]:cmd(db,"run",j["job"])
      reject(run())
      cmd(db,"run",jobs[-1]["job"])
      for model in files:cmd(db,"promote",model,"comparison")
      before=db.read_bytes()
      with ThreadPoolExecutor(2) as ex:res=list(ex.map(lambda _:run(),range(2)))
      self.assertEqual([r.returncode for r in res],[0,0]);self.assertEqual(res[0].stdout,res[1].stdout)
      self.assertEqual(before,db.read_bytes())
      # The group JSON intentionally exceeds the single-packet decoder's ceiling only for larger groups.
      report=json.loads(res[0].stdout);self.assertEqual(report["job_count"],5);self.assertEqual(report["rows"],4213)
      for submitted,obt in zip(jobs,report["jobs"]):
        self.assertEqual(obt["receipt"]["version"],"published")
        self.assertEqual(obt["result"],native(submitted["model"],d/"models"/f'{submitted["model"]}-published',refs[submitted["job"]],root))
      self.assertEqual(run().stdout,res[0].stdout)
      c=lb.open_db(db);j=jobs[0]["job"];q=lb.jo(c,j);r=lb.decode(bytes(q["receipt"]));result=lb.decode(bytes(q["result"]))
      result["predictions"][0]="altered";raw2=lb.enc(result);r["result_sha256"]=lb.digest(raw2)
      c.execute("UPDATE job SET result=?,receipt=? WHERE id=?",(raw2,lb.enc(r),j));c.close()
      reject(run())
      (H/"EXPORT-RESULT.json").write_bytes(lb.enc({"jobs":report["job_count"],"native_rows":report["rows"],"export_sha256":lb.digest(res[0].stdout),"incomplete_zero_output":True,"wrong_pin_zero_output":True,"tampered_result_even_with_recomputed_receipt_rejected":True,"concurrent_exact_export":True,"database_unchanged":True,"original_versions_after_promotion":True}))
if __name__=="__main__":unittest.main()
