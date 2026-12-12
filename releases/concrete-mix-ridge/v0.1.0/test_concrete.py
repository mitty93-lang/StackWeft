# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from inference import ATTR,load,mixtures,predict,replay,split,split_hash

ROOT=Path(__file__).resolve().parent
RUN=ROOT/"verified-run"


class Concrete(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((RUN/"evaluation.json").read_bytes())
        self.m=load(RUN/"weights.json")

    def test_input_revision_rows_and_groups(self):
        p=RUN/"observations.csv"
        rows,raw=mixtures(p)
        self.assertEqual((raw,len(rows)),(1030,1005))
        self.assertEqual(hashlib.sha256(p.read_bytes()).hexdigest(),self.report["dataset_csv_sha256"])
        parts=split(rows)
        unions=[]
        for k,v in parts.items():
            groups={r[:7] for r in v}
            self.assertFalse(any(groups&g for g in unions))
            unions.append(groups)
            self.assertEqual(split_hash(v),self.report["splits"][k]["sha256"])
            self.assertEqual(len(groups),self.report["splits"][k]["mix_groups"])
        self.assertEqual(sum(map(len,unions)),428)

    def test_frozen_metrics(self):
        self.assertEqual(replay(RUN),self.report["quantized"])
        self.assertEqual(self.report["quantized"]["test"]["mae_mpa"],5.530845)
        self.assertLess(self.report["quantized"]["test"]["mae_mpa"],self.report["baseline_linear"]["test"]["mae_mpa"])

    def test_encoding_and_attribution(self):
        self.assertEqual(self.m["attribution"],ATTR)
        self.assertEqual(len(self.m["coefficients"])*2,90)
        self.assertLess(self.report["max_validation_prediction_change_mpa"],0.01)

    def test_reject_bad_features(self):
        vals=json.loads((RUN/"example.json").read_bytes())
        for x in (vals[:7],vals[:7]+[0],vals[:7]+[float("inf")],vals[:7]+[True]):
            with self.subTest(x=x),self.assertRaises(ValueError):
                predict(self.m,x)

    def test_reject_bad_weights(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"weights.json")
            for data in ("[]",'{"degree":2,"degree":3}',json.dumps({**self.m,"scale":[0]*8}),
                         json.dumps({**self.m,"coefficients":[1]})):
                p.write_text(data,encoding="utf-8")
                with self.subTest(data=data[:60]),self.assertRaises(ValueError):
                    load(p)

    def test_cli_public_example(self):
        r=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(RUN/"weights.json"),
                          str(RUN/"example.json")],capture_output=True,text=True,check=True)
        self.assertIn(ATTR,r.stderr)
        self.assertEqual(json.loads(r.stdout),{"estimated_mpa":28.510701})
