from contextlib import closing
import csv
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from foldfence import ATTR,audit,csv_rows

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/"fixtures/wine-excerpt.csv"
CMD=[sys.executable,str(ROOT/"foldfence.py"),str(FIXTURE),"--delimiter",";"]

class FoldTests(unittest.TestCase):
    def get(self,keys=None,label="quality",split="demo_fold",rows=None):
        with closing(sqlite3.connect(":memory:")) as d:
            header,result=audit(d,csv_rows(FIXTURE,";") if rows is None else iter(rows),keys,label,split)
            kept=[r[0] for r in d.execute("select row_id from keep order by row_id")]
        return result,kept

    def test_real_cross_split(self):
        out,kept=self.get()
        self.assertEqual(kept,[2,4]);self.assertEqual(out["summary"]["quarantined_rows"],2)
        self.assertEqual(out["review"][0]["row_ids"],[1,3])

    def test_real_reduced_key_conflict(self):
        out,kept=self.get(["fixed acidity"],split=None)
        self.assertEqual(out["summary"]["conflicting_label_groups"],1)
        self.assertEqual(len(kept),1)

    def test_dedup_without_fold_check(self):
        header,*records=list(csv_rows(FIXTURE,";"))
        key=[k for k in header if k not in ("quality","demo_fold")]
        out,kept=self.get(key,split=None)
        self.assertEqual(out["summary"]["duplicate_rows_removed"],1)
        self.assertEqual(kept,[1,2,4])

    def test_report_cli(self):
        p=subprocess.run(CMD+["--all-features","--label","quality","--split","demo_fold","--require-no-quarantine"],
                         check=False,capture_output=True,text=True)
        self.assertEqual(p.returncode,3)
        self.assertIn(ATTR,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((ROOT/"example-report.json").read_text()))

    def test_clean_cli(self):
        p=subprocess.check_output(CMD+["--all-features","--label","quality","--split","demo_fold","--format","csv"],text=True)
        self.assertEqual(p,(ROOT/"example-clean.csv").read_text())

    def test_replayed_real_data_20000_rows(self):
        header,*records=list(csv_rows(FIXTURE,";"))
        out,kept=self.get(rows=[header,*(records*5000)])
        self.assertEqual(out["summary"]["input_rows"],20000)
        self.assertEqual(out["summary"]["quarantined_rows"],10000)
        self.assertEqual(kept,[2,4])

    def test_bad_policy(self):
        p=subprocess.run(CMD+["--key","quality","--label","quality"],capture_output=True,text=True)
        self.assertEqual(p.returncode,2)
        self.assertEqual(p.stdout,"")

    def test_bad_csv_width(self):
        with tempfile.TemporaryDirectory() as t:
            path=Path(t)/"bad.csv"
            original=FIXTURE.read_text().splitlines()
            path.write_text(original[0]+"\n"+original[1]+";"+original[1].split(";")[0]+"\n")
            with self.assertRaisesRegex(ValueError,"invalid width"):
                list(csv_rows(path,";"))

    def test_partition_accounting(self):
        r,_=self.get()
        s=r["summary"]
        self.assertEqual(s["input_rows"],s["retained_rows"]+s["quarantined_rows"]+s["duplicate_rows_removed"])
