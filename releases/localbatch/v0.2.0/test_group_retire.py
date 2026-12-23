import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb,group_submit as gs,group_run as gr,group_export as ge
from demo_workflow import cmd
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_retirement(self):
    with tempfile.TemporaryDirectory() as td:
      t=Path(td);db=t/"work.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      cmd(db,"init");jobs=[]
      for m,fs in files.items():
        for v in ("published","comparison","next"):
          src="comparison" if v=="next" else v;cmd(db,"register",m,v,d/"models"/(m+"-"+src),"--pin",pins[m+"-"+src])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(fs):jobs.append({"job":f"{m}-{i}","model":m,"input":lb.decode(f.read_bytes())})
      raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});pp=lb.digest(raw);c=lb.open_db(db);r=gs.submit(c,raw,pp);rp=lb.digest(lb.enc(r));c.close()
      targets=t/"targets.json";targets.write_bytes(lb.enc([{"name":m,"version":"published"} for m in files]));plan=t/"plan.json"
      def call(mode,path,*a):return subprocess.run([sys.executable,"-B",str(H/"group_retire.py"),str(db),mode,str(path),*a],capture_output=True,timeout=60)
      self.assertEqual(call("inspect",targets).returncode,2)
      for m in files:cmd(db,"promote",m,"comparison")
      self.assertEqual(call("inspect",targets).returncode,2)
      for m in files:cmd(db,"promote",m,"next")
      self.assertEqual(call("inspect",targets).returncode,2)
      c=lb.open_db(db);gr.run(c,raw,pp,rp);before=ge.export(c,raw,pp,rp);c.close()
      res=call("inspect",targets);self.assertEqual(res.returncode,0,res.stderr);plan.write_bytes(res.stdout);pin=lb.digest(res.stdout)
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_retire BEFORE UPDATE OF revoked ON model WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'second retire failed'); END");c.close()
      self.assertEqual(call("apply",plan,"--pin",pin).returncode,2);self.assertEqual(sum(x["revoked"] for x in cmd(db,"inventory")["models"]),0)
      c=lb.open_db(db);c.execute("DROP TRIGGER abort_retire");c.close()
      with ThreadPoolExecutor(2) as ex:rs=list(ex.map(lambda _:call("apply",plan,"--pin",pin),range(2)))
      self.assertEqual([x.returncode for x in rs],[0,0],[x.stderr for x in rs]);self.assertEqual(rs[0].stdout,rs[1].stdout);self.assertEqual(sum(x["revoked"] for x in cmd(db,"inventory")["models"]),2)
      c=lb.open_db(db);after=ge.export(c,raw,pp,rp);c.close();self.assertEqual(before,after);self.assertEqual(lb.decode(after)["rows"],4213)
      for m in files:cmd(db,"rollback",m)
      self.assertEqual({x["version"] for x in cmd(db,"inventory")["active"]},{"comparison"})
      (H/"RETIRE-RESULT.json").write_bytes(lb.enc({"retired":2,"historical_rows":4213,"rollback_preserved":True,"queued_and_previous_blocked":True,"receipt":lb.decode(rs[0].stdout)}))
