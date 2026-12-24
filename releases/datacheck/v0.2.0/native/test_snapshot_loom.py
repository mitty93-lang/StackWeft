import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from snapshot_loom import compare,load_snapshot
ROOT=Path(__file__).resolve().parent


class SnapshotTests(unittest.TestCase):
    def file(self,data):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        p=Path(t.name)/"snap.csv";p.write_text(data,encoding="utf-8")
        return p

    def test_digest_ignores_representation_not_values(self):
        a=load_snapshot(self.file("id,value\na, A\nb,B\n"),["id"])
        b=load_snapshot(self.file("value,id\nB,b\n\" A\",a\n"),["id"])
        self.assertEqual(a["snapshot_sha256"],b["snapshot_sha256"])
        self.assertNotEqual(a["raw_sha256"],b["raw_sha256"])
        self.assertEqual(compare(a,b)["totals"],{"added":0,"removed":0,"changed":0})

    def test_composite_key_and_multiline_values(self):
        a=load_snapshot(self.file('id,zone,value\na,z,"one\ntwo"\na,y,b\n'),["id","zone"])
        self.assertEqual(a["rows"][("a","z")]["value"],"one\ntwo")
        with self.assertRaisesRegex(ValueError,"duplicate"):
            load_snapshot(self.file("id,zone\na,z\na,z\n"),["id","zone"])

    def test_malformed_inputs_fail(self):
        for data in ("id,id\nx,y\n","id,v\nx\n","id,v\n,one\n","id,v\nx,\"abc\n"):
            with self.subTest(data=data),self.assertRaises((ValueError, __import__("csv").Error)):
                load_snapshot(self.file(data),["id"])

    def test_diff_keeps_values_private_by_default(self):
        a=load_snapshot(ROOT/"snapshot-before.csv",["id"])
        b=load_snapshot(ROOT/"snapshot-after.csv",["id"])
        diff=compare(a,b)
        self.assertEqual(diff["totals"],{"added":1,"removed":1,"changed":1})
        self.assertEqual(diff["schema_drift"],{"added":["note"],"removed":[]})
        self.assertEqual(diff["changes_per_column"],{"status":1})
        self.assertNotIn("values",diff["changed"][0])
        self.assertNotIn("key",diff["added"][0])
        self.assertEqual(compare(a,b,True)["changed"][0]["values"]["status"]["before"],"review")

    def test_cli_example_and_exit_3(self):
        command=[sys.executable,str(ROOT/"snapshot_loom.py"),"compare",
                 str(ROOT/"snapshot-before.csv"),str(ROOT/"snapshot-after.csv"),"--key","id"]
        p=subprocess.run(command+["--fail-on-drift"],capture_output=True,text=True)
        self.assertEqual(p.returncode,3)
        self.assertEqual(json.loads(p.stdout),json.loads((ROOT/"snapshot-diff.json").read_text()))

    def test_cli_fails_closed_on_hash_mismatch(self):
        cmd=[sys.executable,str(ROOT/"snapshot_loom.py"),"compare",
             str(ROOT/"snapshot-before.csv"),str(ROOT/"snapshot-after.csv"),"--key","id"]
        p=subprocess.run(cmd+["--expect-before-sha256","0"*64],capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stdout,"")
        h=load_snapshot(ROOT/"snapshot-before.csv",["id"])["snapshot_sha256"]
        self.assertEqual(subprocess.run(cmd+["--expect-before-sha256",h],capture_output=True).returncode,0)
