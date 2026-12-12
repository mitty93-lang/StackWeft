"""Qualification using the exact UCI test bytes and the complete released weights."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from build_card import card
from inference import evaluate,evaluation_rows,fingerprint,predict,read_json,unpack

ROOT=Path(__file__).resolve().parent
W=ROOT/"verified-run/weights.json"
EV=ROOT/"verified-run/evaluation.json"
PACKET=ROOT/"verified-run/held-out-data.b64"
EX=ROOT/"pixels-example.json"


class Tests(unittest.TestCase):
    def test_complete_tensors(self):
        w,b,v,c=unpack(read_json(W,32768))
        self.assertEqual((len(w),len(w[0]),len(b),len(v),len(v[0]),len(c)),(48,64,48,10,48,10))

    def test_original_holdout_fingerprint(self):
        self.assertEqual(fingerprint(evaluation_rows(PACKET)),json.loads(EV.read_text())["splits"]["test"]["sha256"])

    def test_full_holdout_replay(self):
        self.assertEqual(evaluate(read_json(W,32768),PACKET),json.loads(EV.read_text())["test"])

    def test_original_sample_cli(self):
        result=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(W),"predict",str(EX)],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(result.stdout),{"digit":0})

    def test_invalid_pixel_type(self):
        pixels=json.loads(EX.read_text())
        pixels[0]=True
        with self.assertRaisesRegex(ValueError,"64 integer"):
            predict(unpack(read_json(W,32768)),pixels)

    def test_bad_weights_and_packet(self):
        obj=read_json(W,32768)
        obj["tensors"][0]["values"]=obj["tensors"][0]["values"][:-4]
        with self.assertRaisesRegex(ValueError,"scale or encoding"):
            unpack(obj)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"damaged"
            p.write_bytes(PACKET.read_bytes()[:-40])
            with self.assertRaises((ValueError,EOFError,OSError)):
                evaluation_rows(p)

    def test_generated_card_matches(self):
        self.assertEqual((ROOT/"MODEL-CARD.md").read_text(),card())
