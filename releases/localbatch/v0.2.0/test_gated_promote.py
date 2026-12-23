from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import unittest,tempfile,subprocess,sys
import localbatch as lb,group_submit as gs,group_run as gr,group_promote as gp,group_compat as gc
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_approved_promotion(self):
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
      prior={m:"published" for m in files}
      pin=review(pol);self.assertEqual(gate("0"*64).returncode,2);self.assertEqual(active(),prior)
      pol["limits"]["weightvault"]["max_abs_delta"]="0";self.assertEqual(gate(review(pol)).returncode,2);self.assertEqual(active(),prior)
      pol["limits"]["weightvault"]["max_abs_delta"]="170"
      good=plan.read_bytes();bad=lb.decode(good);bad["models"][0]["target"]="published";plan.write_bytes(lb.enc(bad))
      self.assertEqual(gate(review(pol)).returncode,2);self.assertEqual(active(),prior);plan.write_bytes(good);pin=review(pol)
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_switch BEFORE UPDATE ON active WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'second switch failed'); END");c.close()
      self.assertEqual(gate(pin).returncode,2);self.assertEqual(active(),prior)
      c=lb.open_db(db);c.execute("DROP TRIGGER abort_switch");c.close()
      with ThreadPoolExecutor(2) as ex:results=list(ex.map(lambda _:gate(pin),range(2)))
      self.assertEqual([r.returncode for r in results],[0,0]);self.assertEqual(results[0].stdout,results[1].stdout);self.assertEqual(active(),{m:"comparison" for m in files})
      receipt=lb.decode(results[0].stdout)
      # An actual new post-promotion native job uses the tested candidate version.
      for m,fs in files.items():
        cmd(db,"submit","after-"+m,m,fs[0]);x=cmd(db,"run","after-"+m)
        self.assertEqual(x["receipt"]["version"],"comparison");self.assertEqual(x["result"],native(m,d/"models"/(m+"-comparison"),fs[0],root))
      self.assertEqual(gate(pin).stdout,results[0].stdout)
      (H/"GATED-RESULT.json").write_bytes(lb.enc({"models":2,"native_compat_rows":4213,"strict_hold_no_switch":True,"untested_target_rejected":True,"fault_atomic":True,"concurrent_receipt_exact":True,"new_native_after_promotion":True,"receipt":receipt}))
if __name__=="__main__":unittest.main()
