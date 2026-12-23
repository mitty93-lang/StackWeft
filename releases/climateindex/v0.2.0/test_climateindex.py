"""Test the delivered, dependency-free CLI against the bundled NOAA source."""
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import climateindex as c

BASE=Path(__file__).resolve().parent
RUN=BASE/"verified-run"

class TestClimateIndex(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(BASE/"climateindex.py"),*map(str,args)],
                              capture_output=True,text=True,cwd=BASE)

    def test_source_identity(self):
        h,rows=c.source_table(c.DEFAULT_DATA)
        self.assertEqual(h,"04b45e47780a71d53d84e67aa1f6bb7629a4bbb5344972236bbba519f5578bf2")
        self.assertEqual(len(rows),1560)
        self.assertEqual(rows[c.period("1895-01")],26.69)
        self.assertEqual(rows[c.period("2024-12")],38.16)

    def test_catalogue_cli(self):
        p=self.cli("catalog")
        self.assertEqual((p.returncode,p.stdout),(0,(RUN/"catalogue.json").read_text()))

    def test_model_slice_cli(self):
        p=self.cli("slice","2023-10","2024-03","--reference")
        self.assertEqual((p.returncode,p.stdout),(0,(RUN/"example-slice.json").read_text()))

    def test_plain_slice(self):
        p=self.cli("slice","1895-01","1895-02")
        self.assertEqual(p.returncode,0)
        z=json.loads(p.stdout)
        self.assertIsNone(z["weights_sha256"])
        self.assertEqual(z["rows"],[{"month":"1895-01","observed_f":26.69},{"month":"1895-02","observed_f":26.6}])

    def test_receipt_replay(self):
        p=self.cli("check",RUN/"example-slice.json")
        self.assertEqual(p.returncode,0);self.assertEqual(json.loads(p.stdout)["status"],"verified")

    def test_tampered_receipt(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"changed.json"; x=json.loads((RUN/"example-slice.json").read_text())
            x["rows"][0]["observed_f"]+=1; x["rows_sha256"]=c.canonical_hash(x["rows"]);f.write_text(c.format_json(x))
            self.assertEqual(self.cli("check",f).returncode,2)

    def test_wrong_source_hash(self):
        self.assertEqual(self.cli("catalog","--sha256","0"*64).returncode,2)

    def test_duplicate_and_gap(self):
        a=c.DEFAULT_DATA.read_text()
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"source.csv"
            for value in (a.replace("189502,26.6","189501,26.6",1),a.replace("189502,26.6\n","",1)):
                f.write_text(value);self.assertEqual(self.cli("catalog","--data",f).returncode,2)

    def test_wrong_unit(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"wrong.csv";f.write_text(c.DEFAULT_DATA.read_text().replace("Degrees Fahrenheit","Degrees Celsius"))
            self.assertEqual(self.cli("catalog","--data",f).returncode,2)

    def test_interval_bounds(self):
        for args in (("2023-10","2023-01"),("1880-10","1880-12"),("2023-13","2024-01")):
            self.assertEqual(self.cli("slice",*args).returncode,2)
        self.assertEqual(self.cli("slice","2009-01","2010-01","--reference").returncode,2)

    def test_holdout_and_model_selection(self):
        e=json.loads((RUN/"evaluation.json").read_text())
        self.assertEqual((e["training_rows"],e["development"]["rows"],e["refit_rows"],e["holdout"]["rows"]),(1260,120,1380,180))
        self.assertEqual(e["selection"],min(c.METHODS,key=lambda k:(e["development"]["mae_f"][k],c.METHODS.index(k))))
        self.assertNotEqual(e["development"]["sha256"],e["holdout"]["sha256"])

    def test_invalid_weights(self):
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/"wrong.json";x=json.loads((RUN/"weights.json").read_text());x["coefficients"]["pooled"][0]=[1]
            f.write_text(c.format_json(x))
            self.assertEqual(self.cli("slice","2023-10","2024-03","--reference","--weights",f).returncode,2)

    def test_train_exact(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t)/"out";p=self.cli("train",c.DEFAULT_DATA,d)
            self.assertEqual(p.returncode,0)
            for f in RUN.iterdir():
                self.assertEqual(f.read_bytes(),(d/f.name).read_bytes(),f.name)

if __name__=="__main__":
    unittest.main()

