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
