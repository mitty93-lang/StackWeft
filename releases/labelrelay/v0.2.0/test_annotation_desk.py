import json,sqlite3,subprocess,sys,tempfile,unittest
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import annotation_desk as a
import labelrelay as l
class Desk(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.db=Path(self.tmp.name)/"desk.db";a.init(self.db,l.RUN/"example.json")
 def test_native_replay(self):
    d=l.read(l.RUN/"example-decisions.json")
    for i,row in enumerate(d["items"]):a.change(self.db,i,row["id"],row["digit"])
    r=a.export(self.db,8,True)
    self.assertEqual(r["receipt"],l.read(l.RUN/"example-labels.json"))
    self.assertEqual(a.snap(self.db)["remaining"],4)
    with self.assertRaises(ValueError):a.export(self.db,8,False)
 def test_no_auto_confirm(self):
    self.assertEqual(a.snap(self.db)["reviewed"],0)
    self.assertEqual(a.export(self.db,0,True)["receipt"]["labels"],[])
 def test_clear_and_relabel(self):
    i=a.snap(self.db)["next"]["id"];a.change(self.db,0,i,4);a.change(self.db,1,i,None);a.change(self.db,2,i,7)
    self.assertEqual(a.export(self.db,3,True)["decisions"]["items"],[{"id":i,"digit":7}])
 def test_transaction_race(self):
    i=a.snap(self.db)["next"]["id"]
    def attempt(d):
      try:a.change(self.db,0,i,d);return True
      except ValueError:return False
    with ThreadPoolExecutor(2) as pool: r=list(pool.map(attempt,[1,2]))
    self.assertEqual(sum(r),1);self.assertEqual(a.snap(self.db)["revision"],1)
 def test_history_tamper(self):
    i=a.snap(self.db)["next"]["id"];a.change(self.db,0,i,4)
    with sqlite3.connect(self.db) as c:c.execute("UPDATE events SET digit=5")
    with self.assertRaises(ValueError):a.snap(self.db)
 def test_complete_export(self):
    for i,row in enumerate(l.read(l.RUN/"example.json")["items"]):a.change(self.db,i,row["id"],1)
    self.assertFalse(a.export(self.db,12,False)["receipt"]["unresolved"])
 def test_cli(self):
    cli=[sys.executable,str(l.RUN.parent/"annotation_desk.py")]
    r=json.loads(subprocess.check_output(cli+["status",str(self.db)]));self.assertEqual(r["remaining"],12)
    ident=r["next"]["id"];r=json.loads(subprocess.check_output(cli+["label",str(self.db),"0",ident,"1"]));self.assertEqual(r["revision"],1)
    out=Path(self.tmp.name)/"export.json";subprocess.check_call(cli+["export",str(self.db),"1",str(out),"--partial"]);self.assertEqual(json.loads(out.read_text())["revision"],1)
