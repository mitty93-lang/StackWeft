from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess,tempfile,unittest,sys
from demo_workflow import cmd,native
import localbatch as lb
import group_submit as gs
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_group_run(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"work.sqlite";p=root/"packet.json";d=H/"demo"
      pins=lb.decode((d/"pins.json").read_bytes());jobs=[];refs={}
      files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      cmd(db,"init")
      for m,fs in files.items():
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(fs):
          name=f"{m}-{i}";jobs.append({"job":name,"model":m,"input":lb.decode(f.read_bytes())});refs[name]=f
      raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});p.write_bytes(raw);pin=lb.digest(raw)
      c=lb.open_db(db);receipt=gs.submit(c,raw,pin);c.close();rp=lb.digest(lb.enc(receipt))
      def run(a=pin,b=rp):return subprocess.run([sys.executable,"-B",str(H/"group_run.py"),str(db),str(p),"--pin",a,"--receipt-pin",b],capture_output=True,timeout=60)
      def status():
        c=lb.open_db(db);r=[x[0] for x in c.execute("SELECT status FROM job ORDER BY id")];c.close();return r
      def fail(r,prior):
        self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"");self.assertEqual(status(),prior)
      fail(run("0"*64),["queued"]*5);fail(run(pin,"0"*64),["queued"]*5)
      cmd(db,"run",jobs[0]["job"])
      prior=status();self.assertEqual(prior.count("complete"),1)
      for m in files:cmd(db,"promote",m,"comparison")
      c=lb.open_db(db);c.execute("CREATE TRIGGER fail_result BEFORE UPDATE ON job WHEN NEW.status='complete' AND NEW.id='weightvault-1' BEGIN SELECT RAISE(ABORT,'second update failed'); END");c.close()
      fail(run(),prior)
      c=lb.open_db(db);c.execute("DROP TRIGGER fail_result");c.close()
      with ThreadPoolExecutor(2) as ex:results=list(ex.map(lambda _:run(),range(2)))
      self.assertEqual([x.returncode for x in results],[0,0]);self.assertEqual(results[0].stdout,results[1].stdout)
      self.assertEqual(status(),["complete"]*5);z=lb.decode(results[0].stdout);self.assertEqual(z["rows"],4213)
      for j in jobs:
        r=cmd(db,"result",j["job"]);self.assertEqual(r["receipt"]["version"],"published")
        self.assertEqual(r["result"],native(j["model"],d/"models"/(j["model"]+"-published"),refs[j["job"]],root))
      self.assertEqual(run().stdout,results[0].stdout)
      exp=subprocess.run([sys.executable,"-B",str(H/"group_export.py"),str(db),str(p),"--pin",pin,"--receipt-pin",rp],capture_output=True,timeout=60)
      self.assertEqual(exp.returncode,0);self.assertEqual(lb.decode(exp.stdout)["rows"],4213)
      # Recomputed result digest cannot make an altered prior result replay valid.
      c=lb.open_db(db);j=jobs[0]["job"];r=lb.jo(c,j);o=lb.decode(bytes(r["result"]));rec=lb.decode(bytes(r["receipt"]));o["predictions"][0]="different";out=lb.enc(o);rec["result_sha256"]=lb.digest(out)
      c.execute("UPDATE job SET result=?,receipt=? WHERE id=?",(out,lb.enc(rec),j));c.close();fail(run(),["complete"]*5)
      (H/"RUN-RESULT.json").write_bytes(lb.enc({"rows":z["rows"],"jobs":z["job_count"],"resume_mixed":True,"injected_update_rollback":True,"concurrent_exact_receipts":True,"original_versions":True,"verified_group_export":True,"wrong_pins_and_tamper_rejected":True,"receipt_sha256":lb.digest(results[0].stdout)}))
if __name__=="__main__":unittest.main()
