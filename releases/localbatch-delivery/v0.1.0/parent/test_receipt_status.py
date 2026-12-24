import unittest,tempfile,subprocess,sys
from pathlib import Path
import localbatch as lb
from demo_workflow import cmd
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_receipt_state(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"status.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());names=("sparseloom","weightvault")
      def gate(*a):return subprocess.run([sys.executable,"-B",str(H/"group_receipt.py"),str(db),*map(str,a)],capture_output=True,timeout=30)
      def status(pin,dbpin=None):
        orig=db.read_bytes();z=subprocess.run([sys.executable,"-B",str(H/"receipt_status.py"),str(db),"--db-sha256",dbpin or lb.digest(orig),"--plan-sha256",pin],capture_output=True,timeout=30)
        self.assertEqual(db.read_bytes(),orig);return z
      def result(pin):
        z=status(pin);self.assertEqual(z.returncode,0,z.stderr);return lb.decode(z.stdout)
      cmd(db,"init")
      for m in names:
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
        cmd(db,"promote",m,"published");cmd(db,"promote",m,"comparison")
      p=root/"plan.json";z=gate("inspect",*names);self.assertEqual(z.returncode,0,z.stderr);p.write_bytes(z.stdout);pin=lb.digest(z.stdout)
      self.assertEqual(gate("apply",p,"--pin",pin).returncode,0)
      current=result(pin);self.assertEqual(current["status"],"current")
      cmd(db,"promote",names[0],"comparison");mixed=result(pin);self.assertEqual(mixed["status"],"mixed")
      cmd(db,"promote",names[0],"published");aba=result(pin);self.assertEqual(aba["status"],"mixed");self.assertTrue(aba["members"][0]["same_version"]);self.assertEqual(aba["members"][0]["status"],"superseded")
      cmd(db,"promote",names[1],"comparison");past=result(pin);self.assertEqual(past["status"],"superseded")
      self.assertEqual(status("0"*64).returncode,2);self.assertEqual(status(pin,"0"*64).returncode,2)
      sidecar=Path(str(db)+"-wal");sidecar.touch();self.assertEqual(status(pin).returncode,2);sidecar.unlink()
      c=lb.open_db(db);c.execute("UPDATE group_receipt SET receipt_sha256=? WHERE pin=?",("0"*64,pin));c.close();self.assertEqual(status(pin).returncode,2)
      (H/"STATUS-RESULT.json").write_bytes(lb.enc({"current":current,"mixed":mixed,"ABA":aba,"superseded":past,"four_negative_controls":True,"snapshot_unchanged":True}))
if __name__=="__main__":unittest.main()
