import unittest,tempfile,subprocess,sys
from pathlib import Path
import localbatch as lb, group_submit as gs
from demo_workflow import cmd,native
H=Path(__file__).resolve().parent
class Test(unittest.TestCase):
 def test_native_backup_resume(self):
  with tempfile.TemporaryDirectory() as td:
   root=Path(td);db=root/"source.sqlite";snapshot=root/"snapshot.sqlite";restored=root/"restored.sqlite"
   d=H/"demo";pins=lb.decode((d/"pins.json").read_bytes());files={"sparseloom":[d/"sparseloom-batch.json"],"weightvault":sorted(d.glob("weightvault-batch-*.json"))}
   cmd(db,"init");jobs=[]
   for m,fs in files.items():
    for v in ("published","comparison"):cmd(db,"register",m,v,d/"models"/(m+"-"+v),"--pin",pins[m+"-"+v])
    cmd(db,"promote",m,"published")
    for i,f in enumerate(fs):
     j=f"{m}-{i}";jobs.append((j,m,f))
   c0=lb.open_db(db);raw=lb.enc({"schema":"stackweft.group-submit.v1","jobs":[{"job":j,"model":m,"input":lb.decode(f.read_bytes())} for j,m,f in jobs]});gs.submit(c0,raw,lb.digest(raw));c0.close()
   for m in files:cmd(db,"promote",m,"comparison")
   for j,_,_ in jobs[:-1]:cmd(db,"run",j)
   def call(action,src,dst,*args):return subprocess.run([sys.executable,"-B",str(H/"workspace_backup.py"),action,str(src),str(dst),*args],capture_output=True,timeout=30)
   # A read-only backup must preserve already committed rows even in WAL mode.
   c=lb.open_db(db);c.execute("PRAGMA journal_mode=WAL");c.execute("PRAGMA wal_autocheckpoint=0")
   c.execute("BEGIN IMMEDIATE");c.execute("INSERT INTO event(verb,name,version,other) VALUES(?,?,?,?)",("test_snapshot_marker","weightvault","comparison",None));c.commit()
   self.assertGreater(Path(str(db)+"-wal").stat().st_size,32)
   r=call("backup",db,snapshot);self.assertEqual(r.returncode,0,r.stderr);z=lb.decode(r.stdout)
   self.assertEqual(z["receipts"],1);self.assertEqual(z["models"],4);self.assertEqual(z["complete"],4);self.assertEqual(z["queued"],1);self.assertEqual(z["completed_rows"]+z["queued_rows"],4213)
   self.assertEqual(call("restore",snapshot,restored,"--pin","0"*64).returncode,2);self.assertFalse(restored.exists())
   r=call("restore",snapshot,restored,"--pin",z["sha256"]);self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(lb.decode(r.stdout),z)
   self.assertEqual(call("restore",snapshot,restored,"--pin",z["sha256"]).returncode,2)
   self.assertEqual(cmd(restored,"inventory"),cmd(db,"inventory"));self.assertEqual(cmd(restored,"inventory")["events"][-1]["verb"],"test_snapshot_marker")
   for j,m,f in jobs:
    result=cmd(restored,"run",j);self.assertEqual(result["receipt"]["version"],"published")
    self.assertEqual(result["result"],native(m,d/"models"/(m+"-published"),f,root))
   self.assertEqual(cmd(db,"status",jobs[-1][0])["status"],"queued")
   c.close()
   (H/"WORKSPACE-BACKUP-RESULT.json").write_bytes(lb.enc({"snapshot":z,"restored_native_rows":4213,"source_queue_unchanged":True,"bad_pin_and_existing_destination_rejected":True}))
 def test_foreign_and_tampered_database(self):
  with tempfile.TemporaryDirectory() as td:
   import sqlite3
   root=Path(td);db=root/"bad.sqlite";out=root/"copy.sqlite"
   c=sqlite3.connect(db);c.execute("PRAGMA user_version=1");c.execute("CREATE TABLE unrelated(id INTEGER)");c.close()
   r=subprocess.run([sys.executable,"-B",str(H/"workspace_backup.py"),"backup",str(db),str(out)],capture_output=True,timeout=30)
   self.assertEqual(r.returncode,2);self.assertFalse(out.exists())
if __name__=="__main__":unittest.main()
