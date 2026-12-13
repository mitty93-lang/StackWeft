"""Real StackWeft catalogue fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import proof_packet as w

CAT=Path(__file__).with_name("catalogue-v0.1.25.json")
RAW,CATOBJ=w.read(CAT)


class ProofTest(unittest.TestCase):
    def test_round_trip_and_source(self):
        ids=["SWO-0437","SWO-0001","SWO-0451"]
        p=w.create(RAW,CATOBJ,ids)
        self.assertEqual([r["id"] for r in p["offerings"]],sorted(ids))
        self.assertTrue(w.compare(RAW,CATOBJ,p)["verified"])
        self.assertFalse(w.compare(RAW+b"\n",CATOBJ,p)["verified"])

    def test_tampering(self):
        p=w.create(RAW,CATOBJ,["SWO-0451"])
        p["offerings"][0]["citations"][0]["url"]=p["offerings"][0]["url"]+"?changed"
        self.assertFalse(w.compare(RAW,CATOBJ,p)["verified"])

    def test_duplicates_and_unknown(self):
        for ids in [["SWO-0001"]*2,["SWO-899999"],["invalid"],[]]:
            with self.subTest(ids=ids),self.assertRaises(ValueError):
                w.create(RAW,CATOBJ,ids)

    def test_boundary_100(self):
        ids=[r["id"] for r in CATOBJ["offerings"][:101]]
        self.assertEqual(len(w.create(RAW,CATOBJ,ids[:100])["offerings"]),100)
        with self.assertRaises(ValueError):
            w.create(RAW,CATOBJ,ids)

    def test_duplicates_in_json(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"x.json");a=w.create(RAW,CATOBJ,["SWO-0451"])
            p.write_text(json.dumps(a)[:-1]+',"schema":"unexpected"}')
            with self.assertRaisesRegex(ValueError,"Duplicate JSON"):
                w.read(p)

    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d,"packet.json")
            cmd=[sys.executable,str(CAT.with_name("proof_packet.py"))]
            ex=cmd+["create","SWO-0451","SWO-0001","--out",str(out)]
            subprocess.run(ex,check=True,capture_output=True)
            first=out.read_bytes()
            same=subprocess.run(ex,capture_output=True)
            self.assertEqual(same.returncode,2)
            self.assertEqual(out.read_bytes(),first)
            verified=subprocess.run(cmd+["verify",str(out)],check=True,capture_output=True)
            self.assertTrue(json.loads(verified.stdout)["verified"])
