"""Tests use original UCI rows, plus rejected edits derived from one observed row."""
from copy import deepcopy
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from terrain import ROOT,PIN,checked_weights,dataset_digest,load,report,rows

class TestTerrain(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.held=ROOT/"data/sat.tst.gz"
        cls.model=ROOT/"verified-run/weights.json"
        cls.forest=load(cls.model)

    def cli(self,*args):
        return subprocess.run([sys.executable,str(ROOT/"terrain.py"),*map(str,args)],
                              capture_output=True,text=True,check=False)

    def test_pinned_corpus(self):
        for name,value in PIN.items():
            self.assertEqual(dataset_digest(ROOT/"data"/(name+".gz")),value)
        training={x for x,_ in rows(ROOT/"data/sat.trn.gz",True)}
        held={x for x,_ in rows(self.held,True)}
        self.assertFalse(training&held)

    def test_model_replay(self):
        expected=json.loads((ROOT/"verified-run/evaluation.json").read_text())["test"]
        self.assertEqual(json.loads(json.dumps(report(self.forest,rows(self.held,True),3)["metrics"])),expected)

    def test_full_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"p.csv"
            done=self.cli(self.held,"--labeled","--weights",self.model,"--predictions",dest)
            self.assertEqual(done.returncode,0,done.stderr)
            result=json.loads(done.stdout)
            self.assertEqual(result["metrics"]["correct"],1807)
            self.assertEqual(len(dest.read_text().splitlines()),2001)
            self.assertEqual(result["review_rows"],57)
            prior=dest.read_bytes()
            self.assertEqual(self.cli(ROOT/"data/example.txt","--predictions",dest).returncode,2)
            self.assertEqual(dest.read_bytes(),prior)

    def test_real_unlabeled_fixture(self):
        done=self.cli(ROOT/"data/example.txt")
        self.assertEqual(done.returncode,0,done.stderr)
        result=json.loads(done.stdout)
        self.assertEqual(result["records"],1)
        self.assertFalse("metrics" in result)

    def test_invalid_label_and_no_partial_file(self):
        with gzip.open(self.held,"rb") as src:
            real=src.readline()
        with tempfile.TemporaryDirectory() as tmp:
            bad=Path(tmp)/"invalid"; dest=Path(tmp)/"predictions.csv"
            bad.write_bytes(real+b" ".join(real.split()[:-1])+b" 6\n")
            result=self.cli(bad,"--labeled","--predictions",dest)
            self.assertEqual(result.returncode,2)
            self.assertIn("line 2",result.stderr)
            self.assertFalse(dest.exists())

    def test_invalid_uint8_uses_observed_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"bad.txt"
            values=(ROOT/"data/example.txt").read_bytes().split()
            values[20]=b"256"
            source.write_bytes(b" ".join(values))
            self.assertEqual(self.cli(source).returncode,2)

    def test_weights_topology_tamper(self):
        model=json.loads(self.model.read_bytes())
        invalid=deepcopy(model)
        invalid["forest"][0][0][2]=0
        with self.assertRaisesRegex(ValueError,"topology"):
            checked_weights(invalid)
        model["classes"]=[7,5,4,3,2,1]
        with self.assertRaisesRegex(ValueError,"schema"):
            checked_weights(model)

    def test_margin_bound(self):
        self.assertEqual(self.cli(ROOT/"data/example.txt","--min-margin",100).returncode,2)
        result=json.loads(self.cli(self.held,"--labeled","--min-margin",0).stdout)
        self.assertEqual(result["review_rows"],0)
