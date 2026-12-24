import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_atomic_native_submission(self):
    with tempfile.TemporaryDirectory() as td:
      root=Path(td);db=root/"test.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());names=("sparseloom","weightvault")
      files={names[0]:[d/"sparseloom-batch.json"],names[1]:sorted(d.glob("weightvault-batch-*.json"))};p=root/"packet.json"
      def gate(pin):return subprocess.run([sys.executable,"-B",str(H/"group_submit.py"),str(db),str(p),"--pin",pin],capture_output=True,timeout=30)
      cmd(db,"init");jobs=[];refs={}
      for m in names:
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/f"{m}-{v}","--pin",pins[f"{m}-{v}"])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(files[m]):
          j=f"{m}-{i}";jobs.append({"job":j,"model":m,"input":lb.decode(f.read_bytes())});refs[j]=f
      def packet(items):
        b=lb.enc({"schema":"stackweft.group-submit.v1","jobs":items});p.write_bytes(b);return lb.digest(b)
      def count():
        c=lb.open_db(db);n=c.execute("SELECT count(*) FROM job").fetchone()[0];c.close();return n
      pin=packet(jobs);self.assertEqual(gate("0"*64).returncode,2);self.assertEqual(count(),0)
      bad=[dict(x) for x in jobs];bad[-1]["input"]={};self.assertEqual(gate(packet(bad)).returncode,2);self.assertEqual(count(),0)
      pin=packet(jobs);c=lb.open_db(db);c.execute("CREATE TRIGGER fail_job BEFORE INSERT ON job WHEN NEW.id='weightvault-0' BEGIN SELECT RAISE(ABORT,'second job failed'); END");c.close()
      self.assertEqual(gate(pin).returncode,2);self.assertEqual(count(),0)
      c=lb.open_db(db);c.execute("DROP TRIGGER fail_job");c.close()
      with ThreadPoolExecutor(2) as ex:out=list(ex.map(lambda _:gate(pin),range(2)))
      self.assertTrue(all(x.returncode==0 for x in out));self.assertEqual(out[0].stdout,out[1].stdout);self.assertEqual(count(),5)
      for m in names:cmd(db,"promote",m,"comparison")
      rows=0
      for v in jobs:
        j,m=v["job"],v["model"];z=cmd(db,"run",j);self.assertEqual(z["receipt"]["version"],"published");self.assertEqual(z["result"],native(m,d/"models"/f"{m}-published",refs[j],root));rows+=z["receipt"]["rows"]
      self.assertEqual(gate(pin).stdout,out[0].stdout);self.assertEqual(count(),5)
      other=[dict(x) for x in jobs];other[0]["job"]="new-job";self.assertEqual(gate(packet(other)).returncode,2);self.assertEqual(count(),5)
      (H/"SUBMIT-RESULT.json").write_bytes(lb.enc({"native_rows":rows,"jobs":count(),"fault_rollback":True,"invalid_batch_rollback":True,"identical_concurrent_recovery":True,"original_versions_after_promotion":True,"historical_replay_after_completion":True,"job_conflict_rejected":True,"receipt":lb.decode(out[0].stdout)}))
if __name__=="__main__":unittest.main()
