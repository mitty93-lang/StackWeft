"""MIT. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import inference
import train

ROOT=Path(__file__).parent
RUN=ROOT/"verified-run"

class Tests(unittest.TestCase):
    def setUp(self):
        self.model=inference.validate(inference.read(RUN/"weights.json"))
        self.x=inference.read(RUN/"example.json")
        self.r=inference.read(RUN/"evaluation.json")

    def test_real_sample_replay(self):
        self.assertEqual(inference.infer(self.model,self.x),inference.read(RUN/"example-result.json"))

    def test_inference_cli(self):
        out=subprocess.check_output([sys.executable,str(ROOT/"inference.py"),
                    str(RUN/"weights.json"),str(RUN/"example.json")])
        self.assertEqual(json.loads(out),inference.read(RUN/"example-result.json"))

    def test_bad_input_shape_and_numeric(self):
        for v in (self.x[:-1],[float("nan")]+self.x[1:],[True]+self.x[1:]):
            with self.assertRaises(ValueError):inference.infer(self.model,v)

    def test_bad_weight_metadata(self):
        m=copy.deepcopy(self.model);m["weights"][0][0]=32768
        with self.assertRaises(ValueError):inference.validate(m)
        m=copy.deepcopy(self.model);m["edges"][0].reverse()
        with self.assertRaises(ValueError):inference.validate(m)

    def test_receipt_arithmetic(self):
        for m in self.r["measured"]["held_out"].values():
            self.assertEqual(m["records"],m["tp"]+m["fp"]+m["fn"]+m["tn"])
            self.assertEqual(m["correct"],m["tp"]+m["tn"])
            self.assertEqual(m["f1"],round(2*m["tp"]/(2*m["tp"]+m["fp"]+m["fn"]),8))
        self.assertEqual(self.r["measured"]["held_out"]["int16"],self.r["measured"]["held_out"]["float"])
        self.assertEqual(self.r["validation"]["float_int16_agreement"], self.r["splits"]["validation"]["records"])

    def test_dataset_binding(self):
        self.assertEqual(self.r["dataset"]["archive_sha256"],train.ARCHIVE_SHA)
        self.assertEqual(sum(x["records"] for x in self.r["splits"].values()),17898)
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,"pinned"):
                train.load(Path(tmp)/"absent.zip")

    def test_declared_feature_order(self):
        self.assertEqual(self.model["features"][2],"profile_excess_kurtosis")
        self.assertEqual(self.model["features"][4],"dm_snr_mean")
        self.assertEqual(sum(len(row) for row in self.model["weights"])+1,129)
