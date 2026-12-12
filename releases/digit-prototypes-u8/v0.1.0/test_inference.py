"""Verify the public model and held-out scores on the real UCI packet."""
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import json
from pathlib import Path
import subprocess
import sys
import unittest
from inference import evaluate, evaluation_rows, predict, read_json, unpack, ATTR

ROOT=Path(__file__).resolve().parent
WEIGHTS=ROOT/"verified-run/weights.json"
PACKET=ROOT/"verified-run/held-out-data.b64"


class Tests(unittest.TestCase):
    def test_full_public_weights(self):
        m=read_json(WEIGHTS,32000)
        self.assertEqual(m["attribution"],ATTR)
        self.assertEqual(len(unpack(m)),80)

    def test_exact_held_out_result(self):
        report=json.loads((ROOT/"verified-run/evaluation.json").read_text())
        self.assertEqual(evaluate(read_json(WEIGHTS,32000),PACKET),report["test"])

    def test_real_example(self):
        real,label=next(evaluation_rows(PACKET))
        self.assertEqual(real,json.loads((ROOT/"pixels-example.json").read_text()))
        self.assertEqual(predict(unpack(read_json(WEIGHTS,32000)),real),label)

    def test_incorrect_feature_count_rejected(self):
        row,_=next(evaluation_rows(PACKET))
        with self.assertRaises(ValueError):
            predict(unpack(read_json(WEIGHTS,32000)),row[:-1])

    def test_corrupt_weights_rejected(self):
        m=read_json(WEIGHTS,32000)
        m["prototypes_base64"]=m["prototypes_base64"][:-4]
        with self.assertRaises(ValueError):
            unpack(m)

    def test_cli_predict(self):
        t=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(WEIGHTS),"predict",str(ROOT/"pixels-example.json")],capture_output=True,text=True)
        self.assertEqual(t.returncode,0,t.stderr)
        self.assertEqual(json.loads(t.stdout)["digit"],next(evaluation_rows(PACKET))[1])
