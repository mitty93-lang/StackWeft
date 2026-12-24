from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import unittest,tempfile,subprocess,sys
import localbatch as lb,group_submit as gs,group_run as gr,group_promote as gp,group_compat as gc
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_combined_promotion_execution(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"work.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      a,b,p,plan,approval=(root/x for x in ("before.json","after.json","policy.json","plan.json","approval.json"))
      cmd(db,"init")
      for m in files:
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
      def stage(path,version):
        jobs=[]
        for m,fs in files.items():
          cmd(db,"promote",m,version)
          for i,f in enumerate(fs):jobs.append({"job":f"{m}-{version}-{i}","model":m,"input":lb.decode(f.read_bytes())})
        raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});path.write_bytes(raw);pin=lb.digest(raw)
        c=lb.open_db(db);r=gs.submit(c,raw,pin);rp=lb.digest(lb.enc(r));gr.run(c,raw,pin,rp);c.close()
        return {"packet_sha256":pin,"receipt_sha256":rp}
      a0=stage(a,"published");b0=stage(b,"comparison")
      for m in files:cmd(db,"promote",m,"published")
      c=lb.open_db(db);pl=gp.inspect(c,[{"name":m,"target":"comparison"} for m in files]);c.close();plan.write_bytes(lb.enc(pl))
      lim={"sparseloom":{"max_changed_fraction":"1/20"},"weightvault":{"max_changed_fraction":"1","max_mean_abs_delta":"100","max_abs_delta":"170"}}
      pol={"schema":"stackweft.group-compatibility.v1","before":a0,"after":b0,"limits":lim}
      def review(x):
        q=lb.enc(x);p.write_bytes(q);c=lb.open_db(db);r=gc.evaluate(c,a.read_bytes(),b.read_bytes(),q,lb.digest(q));c.close()
        ap=lb.enc({"schema":"stackweft.gated-promotion.v1","policy_sha256":lb.digest(q),"compatibility_sha256":lb.digest(lb.enc(r)),"promotion_plan_sha256":lb.digest(plan.read_bytes())});approval.write_bytes(ap);return lb.digest(ap)
      def gate(pin):return subprocess.run([sys.executable,"-B",str(H/"gated_promote.py"),str(db),str(a),str(b),str(p),str(plan),str(approval),"--pin",pin],capture_output=True,timeout=60)
      def active():return {x["name"]:x["version"] for x in cmd(db,"inventory")["active"]}
      pin=review(pol);new=root/"new.json";both=root/"combined.json";jobs=[]
      for m,fs in files.items():
        for i,f in enumerate(fs):jobs.append({"job":f"first-{m}-{i}","model":m,"input":lb.decode(f.read_bytes())})
      new.write_bytes(lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs}));both.write_bytes(lb.enc({"schema":"stackweft.promote-admit.v1","promotion_approval_sha256":pin,"new_packet_sha256":lb.digest(new.read_bytes())}));bp=lb.digest(both.read_bytes())
      exec_approval=root/"execute.json";exec_approval.write_bytes(lb.enc({"schema":"stackweft.promote-execute.v1","combined_admission_sha256":bp}));ep=lb.digest(exec_approval.read_bytes())
      def combined(pin):return subprocess.run([sys.executable,"-B",str(H/"promote_execute.py"),str(db),str(a),str(b),str(p),str(plan),str(approval),str(new),str(both),str(exec_approval),"--pin",pin],capture_output=True,timeout=60)
      self.assertEqual(combined("0"*64).returncode,2)
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_first_score BEFORE UPDATE OF status ON job WHEN NEW.id='first-weightvault-0' BEGIN SELECT RAISE(ABORT,'second model score commit failed'); END");c.close()
      self.assertEqual(combined(ep).returncode,2);self.assertEqual(active(),{m:"published" for m in files});c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],10);c.execute("DROP TRIGGER abort_first_score");c.close()
      with ThreadPoolExecutor(2) as ex:rr=list(ex.map(lambda _:combined(ep),range(2)))
      self.assertEqual([x.returncode for x in rr],[0,0],[x.stderr for x in rr]);self.assertEqual(rr[0].stdout,rr[1].stdout);self.assertEqual(active(),{m:"comparison" for m in files})
      result=lb.decode(rr[0].stdout);r=result["execution"];self.assertEqual(r["rows"],4213);self.assertTrue(all(x["version"]=="comparison" for x in r["receipts"]));self.assertEqual(combined(ep).stdout,rr[0].stdout)
      import group_export as ge
      c=ge.open_read(db);raw=ge.export(c,new.read_bytes(),lb.digest(new.read_bytes()),result["promotion_admission"]["submission_receipt_sha256"]);c.close()
      self.assertEqual(lb.decode(raw)["rows"],4213)
      args=[sys.executable,"-B",str(H/"promotion_audit.py"),str(db),str(a),str(b),str(p),str(plan),str(approval),str(new),str(both),str(exec_approval),"--pin",ep,"--receipt-pin",lb.digest(rr[0].stdout)]
      # Subsequent active-model changes must not invalidate the immutable historical audit.
      for m in files:cmd(db,"promote",m,"published")
      saved=db.read_bytes();q=subprocess.run(args,capture_output=True,timeout=90)
      self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(db.read_bytes(),saved)
      evidence=lb.decode(q.stdout);self.assertEqual(evidence["first_group"]["rows"],4213)
      self.assertEqual(evidence["compatibility"]["rows"],4213)
      self.assertEqual(evidence["first_group"],result["execution"])
      self.assertEqual(subprocess.run(args[:-1]+["0"*64],capture_output=True,timeout=90).returncode,2)
      c=lb.open_db(db);event=evidence["historical_switch"]["models"][0]["switch_event"];c.execute("UPDATE event SET other='changed' WHERE event_id=?",(event,));c.close()
      self.assertEqual(subprocess.run(args,capture_output=True,timeout=90).returncode,2)
      (H/"PROMOTION-AUDIT-RESULT.json").write_bytes(lb.enc(evidence))
      (H/"PROMOTE-EXECUTE-RESULT.json").write_bytes(lb.enc({"rows":4213,"jobs":5,"all_stages_rolled_back":True,"concurrent_receipt_exact":True,"receipt":result}))
if __name__=="__main__":unittest.main()
