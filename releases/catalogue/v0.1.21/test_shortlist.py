"""StackWeft procurement shortlist integration and output tests."""
import csv
import json
from pathlib import Path
import subprocess
import sys
import unittest
from shortlist import ATTR,rank,csv_text
from stackweft import read_catalogue
ROOT=Path(__file__).resolve().parent
CAT=ROOT/"catalogue-v0.1.21.json"

class ShortlistTests(unittest.TestCase):
    def setUp(self):self.d=read_catalogue(CAT)

    def test_exhaustive_source_relations(self):
        want=["SW-11-01","SW-11-02","SW-11-05"]
        r=rank(self.d,want,1)
        wanted={(o["provider"],c,o["id"],o.get("capability_sources",{}).get(c,o["source_url"]))
                for o in self.d["offerings"] for c in o["category_ids"] if c in want}
        seen={(row["provider"],m["category_id"],o["id"],o["source"]) for row in r["providers"]
               for m in row["matches"] for o in m["offerings"]}
        self.assertEqual(seen,wanted)
        for row in r["providers"]:
            self.assertEqual(row["covered"]+len(row["missing"]),3)

    def test_threshold_and_ranking(self):
        r=rank(self.d,["SW-11-01","SW-11-02"],2)
        self.assertTrue(r["providers"])
        self.assertTrue(all(x["covered"]==2 and not x["missing"] for x in r["providers"]))
        self.assertEqual([x["provider"] for x in r["providers"]],sorted((x["provider"] for x in r["providers"]),key=str.casefold))

    def test_unmapped_is_not_a_zero_provider_error(self):
        data={**self.d,"offerings":self.d["offerings"][:346]}
        l={i for o in data["offerings"] for i in o["category_ids"]}
        c=next(x["id"] for x in self.d["categories"] if x["id"] not in l)
        r=rank(data,[c],1)
        self.assertEqual(r["unmapped_requirements"],[c])
        self.assertEqual(r["providers"],[])

    def test_cli_formats_and_invalid_arguments(self):
        cli=[sys.executable,str(ROOT/"shortlist.py")]
        p=subprocess.run(cli+["SW-11-01","SW-11-02","--format","csv"],text=True,capture_output=True,check=True)
        self.assertIn(ATTR,p.stderr)
        rows=list(csv.DictReader(p.stdout.splitlines()))
        self.assertTrue(rows)
        self.assertTrue(all(len(r["catalogue_sha256"])==64 for r in rows))
        for argv in (["SW-11-01","SW-11-01"],["SW-99-01"],["SW-11-01","--min-covered","2"]):
            self.assertEqual(subprocess.run(cli+argv,capture_output=True).returncode,2)

    def test_csv_cells(self):
        self.assertEqual(csv_text("  +sample"),"'  +sample")
        self.assertEqual(csv_text("safe"),"safe")

    def test_cross_domain_manifest(self):
        r=json.loads((ROOT/"cross-domain-round8.json").read_text())
        self.assertEqual(r,self.d["offerings"][286:316])
        cats={c["id"]:c for c in self.d["categories"]}
        types=[cats[o["category_ids"][0]] for o in r]
        self.assertEqual(len({c["domain"] for c in types}),30)
        self.assertEqual({c["type"] for c in types},{"product","resource","service","tool"})
