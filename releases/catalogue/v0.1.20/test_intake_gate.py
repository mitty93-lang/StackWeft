import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import intake_gate as w

ROOT=Path(__file__).parent
LIVE=(ROOT/"catalogue-v0.1.20.json").read_bytes()
PROPOSAL=(ROOT/"cross-domain-round11.json").read_bytes()


def previous():
    d=json.loads(LIVE)
    return w.canonical({**d,"version":"0.1.19","offerings":d["offerings"][:-30]})


class IntakeTests(unittest.TestCase):
    def test_real_round_reconstructs_snapshot(self):
        report,merged=w.inspect_plan(previous(),PROPOSAL,True)
        self.assertEqual(merged,LIVE)
        self.assertEqual(len(report["results"]),30)
        self.assertEqual(report["candidate_sha256"],w.digest(LIVE))

    def test_reject_duplicate_id(self):
        d=json.loads(PROPOSAL);d[0]["id"]="SWO-0001"
        report,data=w.inspect_plan(previous(),w.canonical(d),True)
        self.assertIsNone(data)
        self.assertIn("continue",report["errors"][0]["error"])

    def test_reject_duplicate_existing_source(self):
        d=json.loads(PROPOSAL)
        d[0]["source_url"]=json.loads(LIVE)["offerings"][0]["source_url"]
        report,data=w.inspect_plan(previous(),w.canonical(d),True)
        self.assertIsNone(data)
        self.assertIn("URL already exists",report["errors"][0]["error"])

    def test_reject_curator_typo(self):
        d=json.loads(PROPOSAL);d[0]["capability_sources"]={}
        self.assertIsNone(w.inspect_plan(previous(),w.canonical(d),True)[1])

    def test_full_round_no_empty_or_missing_domain(self):
        d=json.loads(PROPOSAL)
        self.assertIsNone(w.inspect_plan(previous(),w.canonical(d[:-1]),True)[1])
        self.assertIsNotNone(w.inspect_plan(previous(),w.canonical(d[:-1]),False)[1])

    def test_reject_credentials(self):
        d=json.loads(PROPOSAL);d[0]["source_url"]="https://abc:secret@example.org/ref"
        report,data=w.inspect_plan(previous(),w.canonical(d))
        self.assertIsNone(data)
        self.assertNotIn("secret",json.dumps(report))

    def test_cli_stages_but_never_overwrites(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/"prev.json",Path(tmp)/"new.json"
            a.write_bytes(previous())
            cmd=[sys.executable,"intake_gate.py",str(a),"cross-domain-round11.json","--full-round","--write-candidate",str(b)]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertEqual(b.read_bytes(),LIVE)
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),previous())
