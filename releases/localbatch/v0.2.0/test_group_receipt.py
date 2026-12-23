import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_recover_after_lost_reply_and_fault(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"proof.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());names=("sparseloom","weightvault")
      files={names[0]:[d/"sparseloom-batch.json"],names[1]:sorted(d.glob("weightvault-batch-*.json"))}
      def gate(*a):return subprocess.run([sys.executable,"-B",str(H/"group_receipt.py"),str(db),*map(str,a)],capture_output=True,timeout=30)
      cmd(db,"init");before={}
      for m in names:
        for v in ("published","comparison"):
          cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(files[m]):
          j=f"{m}-base-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j)
          self.assertEqual(r["result"],native(m,d/"models"/f"{m}-published",f,root));before[m,i]=r
        cmd(db,"promote",m,"comparison")
      p=root/"plan.json";r=gate("inspect",*names);self.assertEqual(r.returncode,0,r.stderr);p.write_bytes(r.stdout);pin=lb.digest(r.stdout)
      # First process exits with success but its stdout is deliberately discarded.
      q=subprocess.run([sys.executable,"-B",str(H/"group_receipt.py"),str(db),"apply",str(p),"--pin",pin],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,timeout=30);self.assertEqual(q.returncode,0,q.stderr)
      inv=cmd(db,"inventory")
      with ThreadPoolExecutor(2) as ex:replays=list(ex.map(lambda _:gate("apply",p,"--pin",pin),range(2)))
      self.assertTrue(all(r.returncode==0 for r in replays));self.assertEqual(replays[0].stdout,replays[1].stdout)
      self.assertEqual(cmd(db,"inventory"),inv)
      for m in names:
        for i,f in enumerate(files[m]):
          j=f"{m}-restored-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j)
          self.assertEqual(r["receipt"]["result_sha256"],before[m,i]["receipt"]["result_sha256"])
          self.assertEqual(r["result"],native(m,d/"models"/f"{m}-published",f,root))
        cmd(db,"promote",m,"comparison")
      later=cmd(db,"inventory")
      # Old committed receipt remains historical after new promotion, no model changes.
      self.assertEqual(gate("apply",p,"--pin",pin).stdout,replays[0].stdout);self.assertEqual(cmd(db,"inventory"),later)
      new=gate("inspect",*names);pp=root/"next.json";pp.write_bytes(new.stdout);newpin=lb.digest(new.stdout)
      c=lb.open_db(db);c.execute("CREATE TRIGGER refuse_receipt BEFORE INSERT ON group_receipt BEGIN SELECT RAISE(ABORT,'receipt insertion fault'); END");c.close()
      fail=gate("apply",pp,"--pin",newpin);self.assertEqual(fail.returncode,2);self.assertIn(b"receipt insertion fault",fail.stderr);self.assertEqual(cmd(db,"inventory"),later)
      c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM group_receipt").fetchone()[0],1);c.execute("DROP TRIGGER refuse_receipt");c.close()
      self.assertEqual(gate("apply",pp,"--pin",newpin).returncode,0)
      self.assertEqual(gate("apply",p,"--pin","0"*64).returncode,2)
      c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM group_receipt").fetchone()[0],2);c.execute("UPDATE group_receipt SET receipt_sha256=? WHERE pin=?",("0"*64,pin));c.close()
      self.assertEqual(gate("apply",p,"--pin",pin).returncode,2)
      (H/"DURABLE-RESULT.json").write_bytes(lb.enc({"restored_rows":sum(v["receipt"]["rows"] for v in before.values()),"restored_batches":len(before),"lost_response_recovered":True,"two_replays_identical":True,"historical_receipt_no_switch":True,"receipt_insert_fault_atomic":True,"corrupt_receipt_rejected":True,"receipt":lb.decode(replays[0].stdout)}))
if __name__=="__main__":unittest.main()
