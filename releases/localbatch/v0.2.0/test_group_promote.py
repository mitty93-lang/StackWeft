import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def test_native_atomic_promotion(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"test.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());names=("sparseloom","weightvault")
      files={names[0]:[d/"sparseloom-batch.json"],names[1]:sorted(d.glob("weightvault-batch-*.json"))}
      def gate(*a):return subprocess.run([sys.executable,"-B",str(H/"group_promote.py"),str(db),*map(str,a)],capture_output=True,timeout=30)
      cmd(db,"init")
      for m in names:
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
        cmd(db,"promote",m,"published");cmd(db,"submit",m+"-queued",m,files[m][0])
      spec=root/"targets.json";spec.write_bytes(lb.enc([{"name":m,"target":"comparison"} for m in names]));p=root/"plan.json"
      def inspect():
        q=gate("inspect",spec);self.assertEqual(q.returncode,0,q.stderr);p.write_bytes(q.stdout);return lb.digest(q.stdout)
      pin=inspect()
      cmd(db,"promote",names[0],"comparison");cmd(db,"promote",names[0],"published")
      inv=cmd(db,"inventory");self.assertEqual(gate("apply",p,"--pin",pin).returncode,2);self.assertEqual(cmd(db,"inventory"),inv)
      pin=inspect()
      c=lb.open_db(db);c.execute("CREATE TRIGGER second_fail BEFORE UPDATE ON active WHEN NEW.name='weightvault' BEGIN SELECT RAISE(ABORT,'second member failed'); END");c.close()
      self.assertEqual(gate("apply",p,"--pin",pin).returncode,2);self.assertEqual(cmd(db,"inventory"),inv)
      c=lb.open_db(db);c.execute("DROP TRIGGER second_fail");c.close()
      with ThreadPoolExecutor(2) as ex:out=list(ex.map(lambda _:gate("apply",p,"--pin",pin),range(2)))
      self.assertTrue(all(x.returncode==0 for x in out));self.assertEqual(out[0].stdout,out[1].stdout)
      after=cmd(db,"inventory");self.assertEqual(len(after["events"])-len(inv["events"]),2)
      rows=0
      for m in names:
        queued=cmd(db,"run",m+"-queued");self.assertEqual(queued["receipt"]["version"],"published")
        self.assertEqual(queued["result"],native(m,d/"models"/f"{m}-published",files[m][0],root))
        for i,f in enumerate(files[m]):
          j=f"{m}-new-{i}";cmd(db,"submit",j,m,f);r=cmd(db,"run",j);self.assertEqual(r["receipt"]["version"],"comparison")
          self.assertEqual(r["result"],native(m,d/"models"/f"{m}-comparison",f,root));rows+=r["receipt"]["rows"]
      cmd(db,"rollback",names[0]);later=cmd(db,"inventory")
      self.assertEqual(gate("apply",p,"--pin",pin).stdout,out[0].stdout);self.assertEqual(cmd(db,"inventory"),later)
      self.assertEqual(gate("apply",p,"--pin","0"*64).returncode,2)
      (H/"PROMOTION-RESULT.json").write_bytes(lb.enc({"native_rows":rows,"two_old_queued_pins_preserved":True,"stale_aba_rejected":True,"atomic_second_member_fault":True,"two_concurrent_byte_identical_receipts":True,"historical_replay_no_switch":True,"receipt":lb.decode(out[0].stdout)}))
if __name__=="__main__":unittest.main()
