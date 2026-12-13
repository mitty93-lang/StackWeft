from pathlib import Path
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import evidence_index as idx

CAT=Path(__file__).parent/"catalogue-v0.1.19.json"


class IndexTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.path=Path(cls.tmp.name)/"index.sqlite"
        idx.build(CAT,cls.path)
        cls.db=idx.connect(cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.db.close();cls.tmp.cleanup()

    def test_complete_db(self):
        self.assertEqual(idx.verify(self.db,CAT)["version"],"0.1.19")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM offering").fetchone()[0],376)
        self.assertEqual(sum(r["mapped_categories"] for r in idx.coverage(self.db)),181)

    def test_coverage_joins(self):
        rows=idx.coverage(self.db)
        self.assertEqual(sum(r["categories"] for r in rows),181)
        self.assertEqual(len({r["domain"] for r in rows}),30)
        self.assertEqual(sum(r["evidence_links"] for r in rows),self.db.execute("SELECT COUNT(*) FROM evidence").fetchone()[0])

    def test_cursor_no_loss(self):
        all_rows=idx.query(self.db,limit=2000)["results"]
        result=idx.query(self.db,limit=23)
        pages=list(result["results"])
        while result["next"]:
            result=idx.query(self.db,after=result["next"],limit=23)
            pages.extend(result["results"])
        self.assertEqual(pages,all_rows)

    def test_filter_and_literal(self):
        result=idx.query(self.db,category="SW-27-01")["results"]
        self.assertEqual([r["offering"] for r in result],["CDAO Assessment and Assurance"])
        self.assertFalse(idx.query(self.db,category="SW-27-01",kind="product")["results"])
        self.assertFalse(idx.query(self.db,provider="' OR 1=1")["results"])

    def test_no_overwrite_and_ro(self):
        with self.assertRaises(FileExistsError):
            idx.build(CAT,self.path)
        with self.assertRaises(sqlite3.OperationalError):
            self.db.execute("DELETE FROM offering")

    def test_tampered_row(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db"
            idx.build(CAT,p)
            with sqlite3.connect(p) as w:
                w.execute("UPDATE offering SET name='changed' WHERE id='SWO-0001'")
            r=idx.connect(p)
            try:
                with self.assertRaisesRegex(ValueError,"data differs"):
                    idx.verify(r,CAT)
            finally:
                r.close()

    def test_cli_live_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"facts #11.sqlite"
            cmd=[sys.executable,"evidence_index.py"]
            subprocess.run([*cmd,"build",str(CAT),str(path)],check=True,capture_output=True)
            v=subprocess.check_output([*cmd,"query",str(path),"--kind","resource","--limit","2"])
            data=json.loads(v)
            self.assertEqual(len(data["results"]),2)
            self.assertTrue(data["next"])
            self.assertEqual(subprocess.run([*cmd,"query",str(path),"--after","bad"],capture_output=True).returncode,2)

    def test_thirty_new_exact(self):
        d=json.loads(CAT.read_text())
        fragment=json.loads(CAT.with_name("cross-domain-round10.json").read_text())
        self.assertEqual(d["offerings"][-30:],fragment)
        categories={x["id"]:x for x in d["categories"]}
        self.assertEqual(len({categories[o["category_ids"][0]]["domain"] for o in fragment}),30)
        self.assertEqual({categories[o["category_ids"][0]]["type"] for o in fragment},{"service","product","resource","tool"})
