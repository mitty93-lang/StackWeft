from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import unittest,tempfile,subprocess,sys
import localbatch as lb,group_submit as gs,group_run as gr,group_promote as gp,group_compat as gc
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_restore_assurance(self):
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
      pin=review(pol);res=gate(pin);self.assertEqual(res.returncode,0,res.stderr)
      receipt=lb.decode(res.stdout);rb=root/"restore.json"
      raw=lb.enc({"schema":"stackweft.reviewed-restore.v1","promotion_approval_sha256":pin,"promotion_receipt_sha256":lb.digest(res.stdout)})
      rb.write_bytes(raw);rp=lb.digest(raw)
      def restore(pin):return subprocess.run([sys.executable,"-B",str(H/"gated_restore.py"),str(db),str(rb),"--pin",pin],capture_output=True,timeout=60)
      self.assertEqual(restore("0"*64).returncode,2)
      self.assertEqual(active(),{m:"comparison" for m in files})
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_restore BEFORE UPDATE ON active WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'second restore failed'); END");c.close()
      self.assertEqual(restore(rp).returncode,2);self.assertEqual(active(),{m:"comparison" for m in files})
      c=lb.open_db(db);c.execute("DROP TRIGGER abort_restore");c.close()
      with ThreadPoolExecutor(2) as ex:results=list(ex.map(lambda _:restore(rp),range(2)))
      self.assertEqual([x.returncode for x in results],[0,0]);self.assertEqual(results[0].stdout,results[1].stdout);self.assertEqual(active(),{m:"published" for m in files})
      for m,fs in files.items():
        cmd(db,"submit","restored-"+m,m,fs[0]);x=cmd(db,"run","restored-"+m)
        self.assertEqual(x["receipt"]["version"],"published");self.assertEqual(x["result"],native(m,d/"models"/(m+"-published"),fs[0],root))
      self.assertEqual(restore(rp).stdout,results[0].stdout)
      rb.write_bytes(raw+b" ");self.assertEqual(restore(lb.digest(raw+b" ")).returncode,2);rb.write_bytes(raw)
      self.assertEqual(active(),{m:"published" for m in files})
      restored=root/"restored.json";jobs=[]
      for m,fs in files.items():
        for i,f in enumerate(fs):jobs.append({"job":f"{m}-restored-group-{i}","model":m,"input":lb.decode(f.read_bytes())})
      raw2=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});restored.write_bytes(raw2)
      p2=lb.digest(raw2);c=lb.open_db(db);r2=gs.submit(c,raw2,p2);r2p=lb.digest(lb.enc(r2));gr.run(c,raw2,p2,r2p);c.close()
      ap=root/"assurance.json";ar=lb.enc({"schema":"stackweft.restore-assurance.v1","restore_approval_sha256":rp,"restore_receipt_sha256":lb.digest(results[0].stdout),"before":a0,"after":{"packet_sha256":p2,"receipt_sha256":r2p}});ap.write_bytes(ar)
      def audit(pin):return subprocess.run([sys.executable,"-B",str(H/"restore_assurance.py"),str(db),str(a),str(restored),str(ap),"--pin",pin],capture_output=True,timeout=60)
      self.assertEqual(audit("0"*64).returncode,2);before_bytes=db.read_bytes();v=audit(lb.digest(ar));self.assertEqual(v.returncode,0,v.stderr);self.assertEqual(db.read_bytes(),before_bytes)
      result=lb.decode(v.stdout);self.assertEqual(result["row_count"],4213);self.assertEqual(len(result["jobs"]),5)
      cmd(db,"promote","sparseloom","comparison");self.assertEqual(audit(lb.digest(ar)).returncode,2)
      (H/"ASSURANCE-RESULT.json").write_bytes(lb.enc(result))
if __name__=="__main__":unittest.main()
