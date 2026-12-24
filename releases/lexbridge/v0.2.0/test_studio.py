import json,sqlite3,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from studio import Studio,init,sha
from legacy import lexbridge as native
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name);self.db=self.p/"workspace.sqlite";init(self.db);self.s=Studio(self.db);self.s.create("BOOK")
    self.a=ROOT/"example.json";self.b=ROOT/"revised.json";self.s.ingest("BOOK",self.a,sha(self.a.read_bytes()),0)
 def mark(self,rev=1):
    s=self.s.show("BOOK",rev)
    for k,x in enumerate(s["suggestions"]):
        text=x["source"];key=x["key"]
        if key=="menu-application-settings.label":self.s.choose("BOOK",rev,key,text,"candidate",0,x["suggestions"][0]["translation"],k)
        elif key=="fictional-manual":self.s.choose("BOOK",rev,key,text,"manual",None,"Notizbuch öffnen" if rev==1 else "Notizbuch schließen",k)
        else:self.s.choose("BOOK",rev,key,text,"skip",None,None,k)
 def test_native_replay(self):
    s=self.s.show("BOOK",1);x=next(x for x in s["suggestions"] if x["key"]=="menu-application-settings.label")
    self.assertEqual([x],json.loads((ROOT/"legacy/verified-run/example-result.json").read_bytes()))
 def test_full_journey(self):
    self.mark();s=self.s.show("BOOK",1);self.assertTrue(s["complete"])
    path=self.p/"result.zip"; self.s.export("BOOK",1,s["receipt_sha256"],path)
    with zipfile.ZipFile(path) as z:
        for l in z.read("SHA256SUMS").decode().splitlines():
            h,n=l.split("  ");self.assertEqual(sha(z.read(n)),h)
        self.assertEqual(native.parse(z.read("translated.ftl").decode()),{"fictional-manual":"Notizbuch öffnen","menu-application-settings.label":"Einstellungen"})
    self.assertTrue(self.s.verify("BOOK",1,s["receipt_sha256"],path)["verified"])
    self.s.export("BOOK",1,s["receipt_sha256"],self.p/"second.zip");self.assertEqual(path.read_bytes(),(self.p/"second.zip").read_bytes())
    with self.assertRaises(FileExistsError):self.s.export("BOOK",1,s["receipt_sha256"],path)
    self.s.ingest("BOOK",self.b,sha(self.b.read_bytes()),1);self.assertFalse(Studio(self.db).show("BOOK",2)["complete"]);self.assertTrue(self.s.verify("BOOK",1,s["receipt_sha256"],path)["verified"])
    with self.assertRaises(ValueError):self.s.choose("BOOK",1,"fictional-manual","Open the notebook","skip",None,None,3)
    self.mark(2);self.assertTrue(self.s.show("BOOK",2)["complete"])
 def test_wrong_choices(self):
    for mode,choice,trans,seq in [("candidate",True,"x",0),("candidate",0,"wrong",0),("manual",None,"{unsupported}",0),("skip",None,"not null",0),("skip",None,None,1)]:
        with self.assertRaises(ValueError):self.s.choose("BOOK",1,"menu-application-settings.label","Settings…",mode,choice,trans,seq)
    with self.assertRaises(ValueError):self.s.choose("BOOK",1,"fictional-manual","stale","skip",None,None,0)
 def test_unreviewed_export(self):
    s=self.s.show("BOOK",1)
    with self.assertRaises(ValueError):self.s.export("BOOK",1,s["receipt_sha256"],self.p/"no.zip")
 def test_pin_cas(self):
    for digest,rev in [(None,1),("0"*64,1),(sha(self.b.read_bytes()),0)]:
        with self.assertRaises(ValueError):self.s.ingest("BOOK",self.b,digest,rev)
 def test_duplicate_json(self):
    p=self.p/"bad.json";p.write_text('{"project":"BOOK","project":"OTHER"}')
    r=subprocess.run([sys.executable,str(ROOT/"studio.py"),str(self.db),"show",str(p)],capture_output=True);self.assertEqual(r.returncode,2);self.assertFalse(r.stdout)
 def test_corrupt_snapshot_head(self):
    self.s.ingest("BOOK",self.b,sha(self.b.read_bytes()),1)
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM snapshots WHERE rev=2")
    with self.assertRaises(ValueError):self.s.list()
    with self.assertRaises(ValueError):self.s.ingest("BOOK",self.b,sha(self.b.read_bytes()),1)
 def test_corrupt_decision_history(self):
    self.mark()
    with sqlite3.connect(self.db) as c:c.execute("DELETE FROM decisions WHERE seq=3")
    with self.assertRaises(ValueError):self.s.show("BOOK",1)
    with self.assertRaises(ValueError):self.s.choose("BOOK",1,"fictional-manual","Open the notebook","skip",None,None,2)
 def test_bad_source(self):
    p=self.p/"invalid.json";p.write_text('{"x":"{unsupported}"}')
    with self.assertRaises(ValueError):self.s.ingest("BOOK",p,sha(p.read_bytes()),1)
 def test_all_skipped(self):
    s=self.s.show("BOOK",1)
    for i,x in enumerate(s["suggestions"]):self.s.choose("BOOK",1,x["key"],x["source"],"skip",None,None,i)
    s=self.s.show("BOOK",1);self.assertTrue(s["complete"])
    with self.assertRaises(ValueError):self.s.export("BOOK",1,s["receipt_sha256"],self.p/"no.zip")
if __name__=="__main__":unittest.main()
