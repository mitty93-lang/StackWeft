import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import shelfthread as s

R=s.RUN
class TestShelfThread(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.d=Path(self.t.name);self.db=self.d/"notes.sqlite"
        self.note=self.d/"note.txt";self.note.write_text("Reference for my reading list: optics and history",encoding="utf-8")
    def cli(self,*a):
        return subprocess.run([sys.executable,"-B",str(R.parent/"shelfthread.py"),*map(str,a)],capture_output=True,text=True,encoding="utf-8")
    def save(self,id="note-a",title="An Electric History",*a):
        return self.cli("save",self.db,id,title,"--note-file",self.note,*a)
    def test_benchmark_replay(self):
        p=self.cli("suggest","--batch",R/"example.json")
        self.assertEqual((p.returncode,p.stdout),(0,(R/"example-suggestions.json").read_text(encoding="utf-8")))
    def test_unknown_title_abstention(self):
        p=self.cli("suggest","qjsxyzz qxzzyzyxz");self.assertEqual(p.returncode,0)
        self.assertEqual(json.loads(p.stdout)["suggestions"],[])
    def test_does_not_save_suggestions(self):
        self.assertEqual(self.cli("suggest","A history of science").returncode,0)
        self.assertFalse(self.db.exists())
        r=json.loads(self.save().stdout)
        self.assertEqual(r["entry"]["tags"],[])
    def test_save_then_tag_search(self):
        r=self.save("note-a","An Electric History","--tag","Science","--tag","science")
        self.assertEqual(r.returncode,0)
        p=self.cli("find",self.db,"OPTICS","--tag","science")
        self.assertEqual(p.returncode,0);self.assertEqual([x["id"] for x in json.loads(p.stdout)["results"]],["note-a"])
        self.assertEqual(json.loads(p.stdout)["results"][0]["tags"],["science"])
    def test_revision_reconciliation(self):
        old=json.loads(self.save().stdout)["entry"]["rev"]
        self.note.write_text("Changed note text")
        self.assertEqual(self.save().returncode,2)
        p=self.save("note-a","An Electric History","--expected",old)
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout)["state"],"updated")
        self.assertNotEqual(json.loads(p.stdout)["entry"]["rev"],old)
    def test_idempotent_save(self):
        self.assertEqual(self.save().returncode,0)
        self.assertEqual(json.loads(self.save().stdout)["state"],"unchanged")
    def test_tampered_note(self):
        self.assertEqual(self.save().returncode,0)
        with sqlite3.connect(self.db) as c:c.execute("UPDATE entries SET note='tampered'")
        self.assertEqual(self.cli("find",self.db,"tampered").returncode,2)
    def test_bad_identifier(self):
        self.assertEqual(self.save("../bad","A good title").returncode,2)
    def test_bad_tag(self):
        self.assertEqual(self.save("note-a","A good title","--tag","?").returncode,2)
    def test_empty_query(self):
        self.assertEqual(self.save().returncode,0)
        self.assertEqual(self.cli("find",self.db).returncode,2)
    def test_unicode_title(self):
        self.assertEqual(s.tokens("Électricité et idées"),["electricite","et","idees"])
    def test_family_split_no_crossovers(self):
        rows=[{"title_key":"same title","authors":["smith","browne"],"id":1},
              {"title_key":"other title","authors":["browne"],"id":2},
              {"title_key":"same title","authors":["jones"],"id":3}]
        self.assertEqual(sorted(map(len,s.assign(rows).values())),[0,0,3])
    def test_selected_model_and_data_pin(self):
        w,_=s.read_model(R/"weights.json")
        e=json.loads((R/"evaluation.json").read_text())
        self.assertEqual(w["source_sha256"],"8c06ec1c46751dc184b640b8a8ed5842c873ae3b621d575f8e76837f12f33eb6")
        self.assertEqual(e["source_sha256"],w["source_sha256"])
        self.assertEqual(e["initial_fit"]+e["development"],e["refit"])
        self.assertEqual(e["refit"]+e["heldout"]["rows"],e["eligible_records"])
        self.assertEqual(e["selected"]["method"],w["method"])
        self.assertLessEqual(e["heldout"]["top1"],e["heldout"]["covered"])
if __name__=="__main__":unittest.main()

