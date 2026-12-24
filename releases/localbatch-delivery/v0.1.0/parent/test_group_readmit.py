import unittest,tempfile,subprocess,sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import localbatch as lb,group_submit as gs,group_run as gr
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_readmission(self):
    with tempfile.TemporaryDirectory() as td:
      t=Path(td);db=t/"work.sqlite";d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
      cmd(db,"init");jobs=[]
      for m,fs in files.items():
        for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
        cmd(db,"promote",m,"published")
        for i,f in enumerate(fs):jobs.append({"job":f"{m}-{i}","model":m,"input":lb.decode(f.read_bytes())})
      raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs});src=t/"src.json";src.write_bytes(raw);pp=lb.digest(raw)
      c=lb.open_db(db);r=gs.submit(c,raw,pp);rp=lb.digest(lb.enc(r));c.close()
      for m in files:cmd(db,"promote",m,"comparison")
      c=lb.open_db(db);targets=[]
      for j in jobs:
        m=j["model"];ev=c.execute("SELECT max(event_id) FROM event WHERE name=? AND verb='promote'",(m,)).fetchone()[0]
        targets.append({"old_job":j["job"],"new_job":"new-"+j["job"],"version":"comparison","model_pin":pins[m+"-comparison"],"switch_event":ev})
      c.close();a={"schema":"stackweft.readmit.v1","source_packet_sha256":pp,"source_receipt_sha256":rp,"targets":targets};ap=t/"approval.json";ap.write_bytes(lb.enc(a));pin=lb.digest(ap.read_bytes())
      def run(p):return subprocess.run([sys.executable,"-B",str(H/"group_readmit.py"),str(db),str(src),str(ap),"--pin",p],capture_output=True,timeout=60)
      self.assertEqual(run("0"*64).returncode,2)
      original_approval=ap.read_bytes();bad=lb.decode(original_approval);bad["targets"][0]["switch_event"]-=1;ap.write_bytes(lb.enc(bad));self.assertEqual(run(lb.digest(ap.read_bytes())).returncode,2);ap.write_bytes(original_approval)
      c=lb.open_db(db);c.execute("CREATE TRIGGER abort_admit BEFORE INSERT ON job WHEN NEW.id='new-weightvault-0' BEGIN SELECT RAISE(ABORT,'second model failed'); END");c.close()
      self.assertEqual(run(pin).returncode,2);c=lb.open_db(db);self.assertEqual(c.execute("SELECT count(*) FROM job").fetchone()[0],5);c.execute("DROP TRIGGER abort_admit");c.close()
      with ThreadPoolExecutor(2) as ex:rs=list(ex.map(lambda _:run(pin),range(2)))
      self.assertEqual([v.returncode for v in rs],[0,0],[v.stderr for v in rs]);self.assertEqual(rs[0].stdout,rs[1].stdout)
      result=lb.decode(rs[0].stdout);c=lb.open_db(db);new=gr.run(c,lb.enc(result["new_packet"]),result["new_packet_sha256"],result["new_submission_receipt_sha256"]);old=gr.run(c,raw,pp,rp);c.close()
      self.assertEqual(new["rows"],4213);self.assertEqual(old["rows"],4213);self.assertTrue(all(x["version"]=="comparison" for x in new["receipts"]));self.assertTrue(all(x["version"]=="published" for x in old["receipts"]));self.assertEqual(run(pin).stdout,rs[0].stdout)
      (H/"READMIT-RESULT.json").write_bytes(lb.enc({"rows_each":4213,"jobs_each":5,"new_versions":"comparison","original_versions":"published","fault_atomic":True,"receipt":result["new_submission_receipt_sha256"]}))
