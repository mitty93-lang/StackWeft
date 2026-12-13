"""Runtime qualification for StackWeft Phone Motion Classifier."""
import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from inference import ATTR,read,validate,infer,LABELS

ROOT=Path(__file__).resolve().parent
RUN=ROOT/"verified-run"


class MotionTests(unittest.TestCase):
    def test_example_and_cli(self):
        out=read(RUN/"example-result.json")
        got=infer(validate(read(RUN/"weights.json")),read(RUN/"example.json"))
        self.assertEqual(out,{"activity":got})
        p=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(RUN/"weights.json"),str(RUN/"example.json")],
                         check=True,capture_output=True,text=True)
        self.assertIn(ATTR,p.stderr)
        self.assertIn(got,p.stdout)

    def test_bad_vectors(self):
        w=validate(read(RUN/"weights.json"));x=read(RUN/"example.json")
        for malformed in (x[:-1], [float("inf"),*x[1:]], [True,*x[1:]], [2,*x[1:]], {"x":x}):
            with self.subTest(kind=type(malformed)),self.assertRaises(ValueError):infer(w,malformed)

    def test_invalid_model(self):
        w=read(RUN/"weights.json")
        for k,bad in (("labels",LABELS[:-1]),("indices",[0,0]),("coefficients",[[1,2]])):
            m=copy.deepcopy(w);m[k]=bad
            with self.subTest(k=k),self.assertRaises(ValueError):validate(m)

    def test_measurement_and_split_receipts(self):
        r=read(RUN/"evaluation.json")
        self.assertEqual(r["splits"]["subject_overlap"],0)
        self.assertEqual(r["splits"]["train"]["subjects"],21)
        self.assertEqual(r["splits"]["test"]["subjects"],9)
        t=r["holdout"]["model"]
        self.assertEqual(t["records"],2947)
        self.assertEqual(sum(map(sum,t["confusion"])),t["records"])
        self.assertEqual(sum(row[i] for i,row in enumerate(t["confusion"])),t["correct"])

    def test_compact_selection(self):
        r=read(RUN/"evaluation.json");w=validate(read(RUN/"weights.json"))
        self.assertEqual(r["selected"],len(w["indices"]))
        self.assertLess(r["selected"],561)
        self.assertLess(r["compression"]["changed_holdout_labels"],30)
        self.assertGreater(r["holdout"]["model"]["macro_f1"],r["holdout"]["centroid"]["macro_f1"])

    def test_cli_error_has_no_partial_prediction(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/"bad.json";a.write_text('[1,2]')
            p=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(RUN/"weights.json"),str(a)],
                             capture_output=True,text=True)
            self.assertEqual((p.returncode,p.stdout),(2,""))
