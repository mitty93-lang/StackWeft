# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from inference import read,load,predict,replay

D=Path(__file__).resolve().parent
R=D/"verified-run"


class Tests(unittest.TestCase):
    def test_held_out(self):
        self.assertEqual(replay(R)["test"]["confusion"],[[14,0,0],[0,14,0],[2,0,12]])

    def test_validation_only_selection(self):
        r=read(R/"evaluation.json")
        self.assertEqual(r["selected_shrinkage"],max(r["validation_trials"],key=lambda x:x["metrics"]["correct"])["shrinkage"])
        self.assertEqual(len(read(R/"train.json")),126)

    def test_cli(self):
        x=subprocess.run([sys.executable,str(D/"inference.py"),str(R/"weights.json"),str(R/"example.json")],
                         text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(x.stdout)["label"],predict(load(R/"weights.json"),read(R/"example.json")))

    def test_invalid_shapes_and_nan(self):
        m=load(R/"weights.json"); x=read(R/"example.json")
        for a in (x[:-1],[float("nan"),*x[1:]],[*x[:2],1.1,*x[3:]]):
            with self.subTest(a=a),self.assertRaises(ValueError):
                predict(m,a)

    def test_weight_payload_shape(self):
        m=read(R/"weights.json");m["scores"]="AA=="
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"weights.json";p.write_text(json.dumps(m))
            with self.assertRaisesRegex(ValueError,"24 serialized coefficients"):
                load(p)

    def test_split_tampering_fails(self):
        with tempfile.TemporaryDirectory() as d:
            clone=Path(d)/"verified-run";shutil.copytree(R,clone)
            p=clone/"test.json"
            p.write_bytes(p.read_bytes()+b" ")
            with self.assertRaisesRegex(ValueError,"split digest changed"):
                replay(clone)

    def test_coefficient_storage(self):
        e=read(R/"evaluation.json")
        self.assertEqual(e["float32_bytes"]*2,e["float64_bytes"])
        self.assertEqual(e["validation_predictions_preserved"],42)
