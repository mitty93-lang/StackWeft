import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

import inference as m

P=Path(__file__).parent/"verified-run"


class Tests(unittest.TestCase):
    def test_verified_cli(self):
        r=subprocess.check_output([sys.executable,"inference.py",str(P/"example.json")])
        self.assertEqual(json.loads(r),m.read(P/"example-result.json"))

    def test_refuses_bad_features(self):
        d=m.read(P/"example.json");nodes=m.validate(m.read(P/"weights.json"))
        for v in [True,float("nan"),-10,361]:
            with self.assertRaises(ValueError):
                m.predict(nodes,dict(d,aspect=v))

    def test_refuses_malformed_tree(self):
        w=m.read(P/"weights.json")
        for replace in [[0,100,0,3],[0,100,3,3],[8],[0,100,len(w["nodes"]),3]]:
            c=copy.deepcopy(w);c["nodes"][0]=replace
            with self.assertRaises(ValueError):
                m.validate(c)

    def test_counts_and_overlap_evidence(self):
        r=m.read(P/"evaluation.json")
        self.assertEqual(r["portable_matches"],r["splits"]["test"]["rows"])
        self.assertEqual(len({s["sha256"] for s in r["splits"].values()}),3)
        p=r["held_out"]["tree"]
        self.assertEqual(sum(map(sum,p["confusion"])),p["total"])
        self.assertEqual(sum(p["confusion"][i][i] for i in range(7)),p["correct"])

    def test_selection_and_measured_tradeoff(self):
        r=m.read(P/"evaluation.json")
        self.assertEqual(r["selected"]["balanced_accuracy"],max(x["balanced_accuracy"] for x in r["validation"]))
        self.assertGreater(r["held_out"]["tree"]["balanced_accuracy"],r["held_out"]["gaussian_nb"]["balanced_accuracy"])
        self.assertLess(r["held_out"]["tree"]["correct"],r["held_out"]["gaussian_nb"]["correct"])
