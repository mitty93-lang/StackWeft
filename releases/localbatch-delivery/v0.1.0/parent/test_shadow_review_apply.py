import unittest,tempfile,subprocess,sys
from fractions import Fraction as F
from pathlib import Path
import localbatch as lb,group_submit as gs,group_run as gr
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_gate(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"w.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      a,b,p=(root/x for x in ("before.json","after.json","policy.json"));cmd(db,"init")
      for m in files:
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
      def stage(path,v):
        jobs=[]
        for m,fs in files.items():
          cmd(db,"promote",m,v)
          for i,f in enumerate(fs):jobs.append({"job":f"{m}-{v}-{i}","model":m,"input":lb.decode(f.read_bytes())})
        raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});path.write_bytes(raw);pin=lb.digest(raw)
        c=lb.open_db(db);r=gs.submit(c,raw,pin);rp=lb.digest(lb.enc(r));gr.run(c,raw,pin,rp);c.close()
        return {"packet_sha256":pin,"receipt_sha256":rp}
      before=stage(a,"published")
      lim={"sparseloom":{"max_changed_fraction":"1/20"},"weightvault":{"max_changed_fraction":"1","max_mean_abs_delta":"100","max_abs_delta":"170"}}
      shadow=root/"shadow.json"
      sp={"schema":"stackweft.shadow-compare.v1","baseline_packet_sha256":before["packet_sha256"],"baseline_receipt_sha256":before["receipt_sha256"],"candidates":{m:{"version":"comparison","model_pin":pins[m+"-comparison"]} for m in files},"limits":lim}
      def check(policy):
        shadow.write_bytes(lb.enc(policy));return subprocess.run([sys.executable,"-B",str(H/"shadow_compare.py"),str(db),str(a),str(shadow),"--pin",lb.digest(shadow.read_bytes())],capture_output=True,timeout=60)
      snap0=db.read_bytes();s1=check(sp);self.assertEqual(s1.returncode,0,s1.stderr);self.assertEqual(db.read_bytes(),snap0)
      shadow_result=lb.decode(s1.stdout);self.assertEqual(shadow_result["rows"],4213)
      import copy
      bad=copy.deepcopy(sp);bad["candidates"]["weightvault"]["model_pin"]="0"*64;self.assertEqual(check(bad).returncode,2)
      strict=copy.deepcopy(sp);strict["limits"]["weightvault"]["max_abs_delta"]="0";self.assertEqual(check(strict).returncode,1)
      self.assertEqual(db.read_bytes(),snap0)
      import group_promote as gp
      from concurrent.futures import ThreadPoolExecutor
      planfile=root/"promotion-plan.json";approval=root/"promote-approval.json"
      c=lb.open_db(db);pl=gp.inspect(c,[{"name":m,"target":"comparison"} for m in files]);c.close()
      planfile.write_bytes(lb.enc(pl));shadow.write_bytes(lb.enc(sp))
      import zipfile
      draft=root/"draft.zip"
      call=[sys.executable,"-B",str(H/"shadow_review.py"),str(db),str(a),str(shadow),str(draft),"--pin",lb.digest(shadow.read_bytes())]
      baseline=db.read_bytes()
      self.assertEqual(subprocess.run(call[:-1]+["0"*64],capture_output=True,timeout=60).returncode,2)
      rr=subprocess.run(call,capture_output=True,timeout=60);self.assertEqual(rr.returncode,0,rr.stderr)
      self.assertEqual(baseline,db.read_bytes());rep=lb.decode(rr.stdout);self.assertEqual(rep["rows"],4213)
      with zipfile.ZipFile(draft) as z:
        self.assertEqual(set(z.namelist()),{"shadow-policy.json","shadow-result.json","promotion-plan.json","review.json"})
        self.assertEqual(z.read("promotion-plan.json"),planfile.read_bytes());self.assertEqual(z.read("shadow-result.json"),s1.stdout);self.assertEqual(z.read("shadow-policy.json"),shadow.read_bytes())
      self.assertTrue(rep["approval_required"]);self.assertEqual(subprocess.run(call,capture_output=True,timeout=60).returncode,2)
      held=root/"held.zip";shadow.write_bytes(lb.enc(strict));heldcall=call.copy();heldcall[6]=str(held);heldcall[-1]=lb.digest(shadow.read_bytes())
      h=subprocess.run(heldcall,capture_output=True,timeout=60);self.assertEqual(h.returncode,1,h.stderr)
      self.assertEqual(lb.decode(h.stdout)["status"],"held")
      self.assertEqual(baseline,db.read_bytes())
      shadow.write_bytes(lb.enc(sp))
      (H/"SHADOW-REVIEW-RESULT.json").write_bytes(rr.stdout)
      auth={"schema":"stackweft.shadow-promotion.v1","policy_sha256":lb.digest(shadow.read_bytes()),"shadow_sha256":lb.digest(s1.stdout),"plan_sha256":lb.digest(planfile.read_bytes())}
      approval.write_bytes(lb.enc(auth));ap=lb.digest(approval.read_bytes())
      def promote(pin):return subprocess.run([sys.executable,"-B",str(H/"shadow_review_apply.py"),str(db),str(a),str(draft),str(approval),"--review-pin",lb.digest(draft.read_bytes()),"--approval-pin",pin],capture_output=True,timeout=60)
      def use(bundle,pin2):return subprocess.run([sys.executable,"-B",str(H/"shadow_review_apply.py"),str(db),str(a),str(bundle),str(approval),"--review-pin",pin2,"--approval-pin",ap],capture_output=True,timeout=60)
      self.assertEqual(use(draft,"0"*64).returncode,2)
      self.assertEqual(use(held,lb.digest(held.read_bytes())).returncode,2)
      with zipfile.ZipFile(draft) as z:ms={n:z.read(n) for n in z.namelist()}
      badzip=root/"bad.zip"
      with zipfile.ZipFile(badzip,"w") as z:
        for n,blob in ms.items():z.writestr(n,blob+b" " if n=="promotion-plan.json" else blob)
      self.assertEqual(use(badzip,lb.digest(badzip.read_bytes())).returncode,2)
      self.assertEqual(promote("0"*64).returncode,2)
      def active():return {x["name"]:x["version"] for x in cmd(db,"inventory")["active"]}
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_second_shadow BEFORE UPDATE OF version ON active WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'second promotion failed'); END");c.close()
      self.assertEqual(promote(ap).returncode,2);self.assertEqual(active(),{m:"published" for m in files})
      c=lb.open_db(db);c.execute("DROP TRIGGER abort_second_shadow");c.close()
      with ThreadPoolExecutor(2) as ex:pr=list(ex.map(lambda _:promote(ap),range(2)))
      self.assertEqual([x.returncode for x in pr],[0,0],[x.stderr for x in pr]);self.assertEqual(pr[0].stdout,pr[1].stdout)
      self.assertEqual(active(),{m:"comparison" for m in files})
      (H/"SHADOW-REVIEW-APPLY-RESULT.json").write_bytes(pr[0].stdout)
      for m in files:cmd(db,"promote",m,"published")
      after=stage(b,"comparison")
      self.assertEqual(check(sp).returncode,2)
      q={"schema":"stackweft.group-compatibility.v1","before":before,"after":after,"limits":lim}
      def plan(d):x=lb.enc(d);p.write_bytes(x);return lb.digest(x)
      def gate(pin):return subprocess.run([sys.executable,"-B",str(H/"group_compat.py"),str(db),str(a),str(b),str(p),"--policy-pin",pin],capture_output=True,timeout=60)
      pin=plan(q);self.assertEqual(gate("0"*64).returncode,2);snap=db.read_bytes();r=gate(pin);self.assertEqual(r.returncode,0);z=lb.decode(r.stdout);self.assertEqual(z["rows"],4213);self.assertEqual(snap,db.read_bytes())
      self.assertEqual(z["models"],shadow_result["models"]);self.assertEqual(z["pairs"],shadow_result["pairs"])
      (H/"SHADOW-RESULT.json").write_bytes(lb.enc(shadow_result))
      for m,fs in files.items():
        vals=[]
        for f in fs:
          x=native(m,d/"models"/(m+"-published"),f,root);y=native(m,d/"models"/(m+"-comparison"),f,root)
          if m=="sparseloom":vals.extend(int(i["class"]!=j["class"]) for i,j in zip(x["predictions"],y["predictions"]))
          else:vals.extend(abs(F(str(i["historical_reference_reactions"]))-F(str(j["historical_reference_reactions"]))) for i,j in zip(x["rows"],y["rows"]))
        v=next(x for x in z["models"] if x["model"]==m);self.assertEqual(v["changed_rows"],sum(bool(i) for i in vals));self.assertEqual(v["rows"],len(vals))
        if m=="weightvault":self.assertEqual({x["metric"]:x["observed"] for x in v["checks"]}["mean_abs_delta"],str(sum(vals)/len(vals)))
      q["limits"]["weightvault"]["max_abs_delta"]="0";h=gate(plan(q));self.assertEqual(h.returncode,1);self.assertEqual(lb.decode(h.stdout)["status"],"hold")
      q["limits"].pop("sparseloom");self.assertEqual(gate(plan(q)).returncode,2)
      self.assertEqual(snap,db.read_bytes());(H/"COMPAT-RESULT.json").write_bytes(lb.enc({"rows":4213,"per_model":z["models"],"strict_limit_hold":True,"missing_policy_and_wrong_pin_rejected":True,"read_only":True,"native_cli_oracle":True}))
if __name__=="__main__":unittest.main()
