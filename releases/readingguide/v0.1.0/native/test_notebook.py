import json,sqlite3,tempfile,unittest,subprocess,sys
from pathlib import Path
import shelfthread as s
from notebook import modify,inspect,export
class Notebook(unittest.TestCase):
 def test_legacy_revision_and_restore(self):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);db=p/"a.db";x=s.entry("reading","Title","old text",["science"]);s.add(db,x,None)
        y=s.entry("reading","Title","new text",["history"]);r=modify(db,y,x["rev"]);self.assertEqual(r["ordinal"],2)
        h=inspect(db,"reading")["history"];self.assertEqual([z["event"] for z in h],["import","edit"])
        self.assertIn("-old text",inspect(db,"reading",(1,2))["note_diff"])
        z=modify(db,{"id":"reading"},y["rev"],1,r["revision_event"]);self.assertEqual(z["entry"],x);self.assertEqual(z["ordinal"],3)
        with self.assertRaises(ValueError):modify(db,y,x["rev"],expected_event=h[0]["digest"])
        self.assertEqual(s.search(db,"old","science")["results"],[x])
        dest=p/"notes.json";export(db,["reading"],dest);self.assertEqual(json.loads(dest.read_text())["entries"],[x])
        with self.assertRaises(ValueError):export(db,["reading"],dest)
 def test_mismatch_and_legacy_conflict(self):
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/"db";x=s.entry("a","Title","Original",[]);modify(db,x,None)
        y=s.entry("a","Title","Changed",[])
        with self.assertRaises(ValueError):modify(db,y,None)
        s.add(db,y,x["rev"])
        with self.assertRaises(ValueError):inspect(db,"a")
 def test_cli(self):
    with tempfile.TemporaryDirectory() as td:
        p=Path(td);db=p/"db";note=p/"note";note.write_text("A private reading note")
        def call(*args):return subprocess.run([sys.executable,"-B","notebook.py",*map(str,args)],capture_output=True)
        a=call("save",db,"book","Title","--note-file",note);self.assertEqual(a.returncode,0,a.stderr)
        rev=json.loads(a.stdout)["entry"]["rev"];note.write_text("next revision")
        b=call("save",db,"book","Title","--note-file",note,"--expected",rev,"--expected-event",json.loads(a.stdout)["revision_event"]);self.assertEqual(b.returncode,0,b.stderr)
        self.assertEqual(call("history",db,"book").returncode,0)
        self.assertEqual(call("diff",db,"book",1,2).returncode,0)
        self.assertEqual(call("restore",db,"book",1,"--expected",json.loads(b.stdout)["entry"]["rev"],"--expected-event",json.loads(b.stdout)["revision_event"]).returncode,0)
