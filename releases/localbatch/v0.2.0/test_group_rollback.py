import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_actual_atomic_native_group(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"proof.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());names=("sparseloom","weightvault")
      def gate(*a):return subprocess.run([sys.executable,"-B",str(H/"group_rollback.py"),str(db),*map(str,a)],capture_output=True,timeout=30)
      cmd(db,"init");baseline={};files={names[0]:[d/"sparseloom-batch.json"],names[1]:sorted(d.glob("weightvault-batch-*.json"))}
      for m in names:
        for v in ("published","comparison"):
          cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(files[m]):
          j=f"{m}-base-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j)
          self.assertEqual(r["result"],native(m,d/"models"/f"{m}-published",f,root));baseline[m,i]=r
        cmd(db,"promote",m,"comparison")
        cmd(db,"submit",m+"-pending",m,files[m][0])
      self.assertEqual(gate("inspect",names[0],names[0]).returncode,2)
      p=root/"plan.json";old=gate("inspect",*names);self.assertEqual(old.returncode,0,old.stderr);p.write_bytes(old.stdout)
      cmd(db,"rollback",names[1]);cmd(db,"promote",names[1],"comparison")
      snapshot=cmd(db,"inventory")
      self.assertEqual(gate("apply",p,"--pin",lb.digest(old.stdout)).returncode,2);self.assertEqual(cmd(db,"inventory"),snapshot)
      fresh=gate("inspect",*reversed(names));self.assertEqual(fresh.returncode,0,fresh.stderr);p.write_bytes(fresh.stdout);pin=lb.digest(fresh.stdout)
      self.assertEqual(gate("apply",p,"--pin","0"*64).returncode,2)
      # Induce an actual SQLite error on the second update after the first writes.
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_second BEFORE UPDATE ON active WHEN OLD.name='weightvault' BEGIN SELECT RAISE(ABORT,'injected transaction fault'); END");c.close()
      failure=gate("apply",p,"--pin",pin);self.assertEqual(failure.returncode,2);self.assertIn(b"injected transaction fault",failure.stderr)
      self.assertEqual(cmd(db,"inventory"),snapshot)
      c=lb.open_db(db);c.execute("DROP TRIGGER abort_second");c.close()
      with ThreadPoolExecutor(2) as ex:r=list(ex.map(lambda _:gate("apply",p,"--pin",pin),range(2)))
      self.assertEqual(sorted(x.returncode for x in r),[0,2]);receipt=lb.decode(next(x.stdout for x in r if x.returncode==0))
      self.assertEqual([x["name"] for x in receipt["models"]],list(names));self.assertTrue(all(x["version"]=="published" for x in receipt["models"]))
      self.assertEqual(len(cmd(db,"inventory")["events"]),len(snapshot["events"])+2)
      for m in names:
        queued=cmd(db,"run",m+"-pending");self.assertEqual(queued["receipt"]["version"],"comparison")
        self.assertEqual(queued["result"],native(m,d/"models"/f"{m}-comparison",files[m][0],root))
        for i,f in enumerate(files[m]):
          j=f"{m}-restored-{i}";cmd(db,"submit",j,m,f);v=cmd(db,"run",j)
          self.assertEqual(v["receipt"]["result_sha256"],baseline[m,i]["receipt"]["result_sha256"])
          self.assertEqual(v["result"],native(m,d/"models"/f"{m}-published",f,root))
          self.assertEqual(cmd(db,"result",f"{m}-base-{i}"),baseline[m,i])
      self.assertEqual(gate("apply",p,"--pin",pin).returncode,2)
      (H/"GROUP-RESULT.json").write_bytes(lb.enc({"receipt":receipt,"restored_rows":sum(x["receipt"]["rows"] for x in baseline.values()),"restored_batches":len(baseline),"second_write_fault_rolled_back_all":True,"stale_member_rejected_all":True,"concurrent_group_successes":1,"concurrent_group_rejections":1,"queued_versions_preserved":True}))
if __name__=="__main__":unittest.main()
