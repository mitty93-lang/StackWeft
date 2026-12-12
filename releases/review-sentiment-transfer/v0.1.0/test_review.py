# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from inference import ATTR,DOMAINS,data,fingerprint,load,normalize,replay,split

BASE=Path(__file__).resolve().parent
R=BASE/"verified-run"


class Review(unittest.TestCase):
    def setUp(self):
        self.receipt=json.loads((R/"evaluation.json").read_bytes())

    def test_sources_and_domain_partition(self):
        for domain in DOMAINS:
            b=(R/(domain+".tsv")).read_bytes()
            self.assertEqual(hashlib.sha256(b).hexdigest(),self.receipt["dataset_sha256"][domain])
        shards=split(data(R))
        self.assertEqual({q[0] for q in shards["test"]},{"yelp"})
        self.assertEqual({q[0] for q in shards["train"]+shards["validation"]},{"amazon","imdb"})
        self.assertEqual(len({q[1] for rows in shards.values() for q in rows}),2970)
        for name,rows in shards.items(): self.assertEqual(fingerprint(rows),self.receipt["splits"][name]["sha256"])

    def test_actual_scores(self):
        self.assertEqual(replay(R),self.receipt["model"])
        self.assertEqual(self.receipt["model"]["test"]["correct"],733)
        self.assertEqual(self.receipt["unigram512"]["test"]["correct"],676)

    def test_full_coefficients_and_provenance(self):
        w=load(R/"weights.json")
        self.assertEqual((len(w["coefficients"]),w["attribution"]),(4096,ATTR))
        self.assertEqual(self.receipt["coefficients"]["validation_prediction_changes"],0)

    def test_optimal_validation_candidate(self):
        t=self.receipt["selection"]
        self.assertEqual(t["dims"],4096)
        self.assertEqual(max(x[-1] for x in t["trials"]),323)

    def test_corrupt_weights_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"w.json");x=json.loads((R/"weights.json").read_bytes())
            x["int8"]=x["int8"][:-5];p.write_text(json.dumps(x))
            with self.assertRaises(ValueError):load(p)

    def test_cli_real_example(self):
        x=json.loads((R/"example.json").read_bytes())
        self.assertEqual(normalize(x),x)
        r=subprocess.run([sys.executable,str(BASE/"inference.py"),str(R/"weights.json"),str(R/"example.json")],
                         capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),{"sentiment":"negative"})
        self.assertIn(ATTR,r.stderr)
