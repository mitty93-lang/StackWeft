"""Functional tests for StackWeft RelationPack."""
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile
from catalogue_bundle import build,verify,spreadsheet,sha

ROOT=Path(__file__).resolve().parent
CAT=ROOT/"catalogue-v0.1.25.json"

class BundleTests(unittest.TestCase):
    def setUp(self):self.raw=CAT.read_bytes()

    def test_build_and_relations(self):
        p=build(self.raw,"spreadsheet");r=verify(p)
        self.assertEqual(r["row_counts"]["categories.csv"],181)
        self.assertEqual(r["row_counts"]["offerings.csv"],556)
        self.assertGreater(r["row_counts"]["relations.csv"],556)
        self.assertEqual(r["catalogue_sha256"],sha(self.raw))

    def test_determinism_and_mode(self):
        a=build(self.raw,"spreadsheet")
        self.assertEqual(a,build(self.raw,"spreadsheet"))
        self.assertNotEqual(a,build(self.raw,"raw"))

    def test_spreadsheet_and_raw_escaping(self):
        d=json.loads(self.raw);d["offerings"][0]["name"]=" =sample"
        for mode,needle in [("spreadsheet",b"' =sample"),("raw",b", =sample")]:
            with ZipFile(io.BytesIO(build(json.dumps(d).encode(),mode))) as z:
                self.assertIn(needle,z.read("offerings.csv"))
        self.assertEqual(spreadsheet("＝sample"),"'＝sample")

    def modified(self,update,rehash):
        with ZipFile(io.BytesIO(build(self.raw,"raw"))) as z:
            d={k:z.read(k) for k in z.namelist()}
        d=update(d)
        if rehash:
            d["SHA256SUMS"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(d.items()) if k!="SHA256SUMS").encode()
        out=io.BytesIO()
        with ZipFile(out,"w") as z:
            for k,v in d.items():z.writestr(k,v)
        return out.getvalue()

    def test_tamper_and_foreign_keys(self):
        def change(x):
            x["relations.csv"]=x["relations.csv"].replace(b"SWO-0001,",b"SWO-9999,",1);return x
        with self.assertRaisesRegex(ValueError,"checksum"):verify(self.modified(change,False))
        with self.assertRaisesRegex(ValueError,"broken"):verify(self.modified(change,True))

    def test_extra_archive_entry(self):
        with self.assertRaisesRegex(ValueError,"unexpected"):
            verify(self.modified(lambda x:{**x,"../outside":b""},False))

    def test_cli_end_to_end_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"bundle.zip"
            c=[sys.executable,str(ROOT/"catalogue_bundle.py")]
            p=subprocess.run(c+["build",str(path)],check=True,capture_output=True)
            v=subprocess.run(c+["verify",str(path)],check=True,capture_output=True)
            self.assertEqual(p.stdout,v.stdout)
            self.assertEqual(subprocess.run(c+["build",str(path)],capture_output=True).returncode,2)

    def test_new_round(self):
        d=json.loads(self.raw);rows=json.loads((ROOT/"cross-domain-round9.json").read_text())
        self.assertEqual(d["offerings"][316:346],rows)
        c={q["id"]:q for q in d["categories"]}
        v=[c[r["category_ids"][0]] for r in rows]
        self.assertEqual(len({x["domain"] for x in v}),30)
        self.assertEqual({x["type"] for x in v},{"product","tool","service","resource"})
