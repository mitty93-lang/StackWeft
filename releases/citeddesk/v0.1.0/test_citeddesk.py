from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import citeddesk as c
HERE=Path(__file__).resolve().parent
Q=HERE/"verified-run"
def cli(*a):return subprocess.run([sys.executable,"-B",str(HERE/"citeddesk.py"),*map(str,a)],capture_output=True)
class Tests(unittest.TestCase):
    def test_archive_workflow(self):
        r=cli("index",Q/"example.txt")
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Q/"example-result.json").read_bytes())
        report=json.loads(r.stdout)
        self.assertGreaterEqual(report["occurrence_count"],2)
    def test_exact_filter_and_provenance(self):
        whole=json.loads(cli("index",Q/"example.txt").stdout)
        key=whole["citations"][0]["key"]
        r=cli("index",Q/"example.txt","--citation",key,"--window","0")
        self.assertEqual(r.returncode,0,r.stderr); got=json.loads(r.stdout)
        self.assertEqual([s["key"] for s in got["citations"]],[key])
        self.assertEqual(got["document_sha256"],whole["document_sha256"])
        for row in got["citations"][0]["occurrences"]:
            self.assertEqual(row["line"],row["context_first_line"])
            self.assertIn(row["matched"],row["context"])
    def test_bad_command_and_bom(self):
        for args in [("--window","-1"),("--citation","x")]:
            r=cli("index",Q/"example.txt",*args);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.txt";p.write_bytes(b"\xff")
            self.assertEqual(cli("index",p).returncode,2)
    def test_cut_accounting(self):
        e=json.loads((Q/"evaluation.json").read_text())
        self.assertEqual(set(e),{"fit","test"})
        self.assertEqual(len({y["split_sha256"] for y in e.values()}),2)
        self.assertGreater(e["test"]["rows"],19)
        for y in e.values():
            for k in ("fitted","literal_attribution","fit_majority"):
                z=y[k]; self.assertEqual(sum(z[m] for m in ("tp","fp","fn","tn")),y["rows"])
                self.assertEqual(z["tp"]+z["fn"],y["positive"])
    def test_correct_neutral_references(self):
        r=c.index_document("See [2020] FcAfC 100, [2020] FCA 100\nAlso [2020] FCA 100 and [2020] HCA 994 \nNo [2020] HCF 12",(0))
        self.assertEqual(r["distinct_citations"],3)
        self.assertEqual(r["occurrence_count"],4)
        p=r["citations"][0]; self.assertEqual(p["key"],"[2020] FCA 100")
        self.assertEqual([x["line"] for x in p["occurrences"]],[1,2])
    def test_fitted_payload_validation(self):
        m=json.loads((Q/"weights.json").read_text()); self.assertIs(c.verify(m),m)
        m["weights"]["attribution"]=float("nan")
        with self.assertRaises(ValueError):c.verify(m)
    def test_curated_case_browse(self):
        r=cli("browse","Linchôdmapwa","--country","Belgium","--tag","Attribution")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)["count"],1)
        self.assertEqual(json.loads(r.stdout)["cases"][0]["url"],"https://legaldb.creativecommons.org/en/cases/1/")
        self.assertEqual(json.loads(cli("browse","no-findings-expected").stdout)["count"],0)
    def test_independent_model_replay(self):
        r=cli("replay-model",Q/"model-example.txt")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,(Q/"model-example-result.json").read_bytes())

    def test_source_gate(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/"input.zip";f.write_bytes(b"not the upstream archive")
            out=Path(tmp)/"export";r=cli("fit",f,out)
            self.assertEqual(r.returncode,2);self.assertFalse(out.exists());self.assertIn(b"manifest mismatch",r.stderr)
