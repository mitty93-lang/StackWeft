import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import portstencil as p
H=Path(__file__).resolve().parent; Q=H/"verified-run"
def run(*a):return subprocess.run([sys.executable,"-B",str(H/"portstencil.py"),*map(str,a)],capture_output=True)
class Tests(unittest.TestCase):
    def test_actual_old_source(self):
        f=H/"examples/legacy-source.txt";old=f.read_bytes()
        r=run("scan",f,"--gate")
        self.assertEqual(r.returncode,1,r.stderr);self.assertEqual(r.stdout,(Q/"scan-result.json").read_bytes())
        self.assertEqual(f.read_bytes(),old)
        a=json.loads(r.stdout);self.assertEqual([z["token"] for z in a["findings"]],["cStringIO","xrange"])
        self.assertTrue(a["parseable_by_this_python3"])
    def test_actual_modern_source(self):
        f=H/"examples/modern-source.txt";r=run("scan",f,"--gate")
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)["count"],0)
    def test_marker_ignores_comments_and_strings(self):
        r=p.scan(b'# import StringIO\nvalue = "xrange(123)"\n')
        self.assertEqual(r["count"],0)
    def test_mixed_imports_no_alias_misclassification(self):
        r=p.scan(b'import Queue as q, ConfigParser as cfg\n')
        self.assertEqual([(z["token"],z["column"]) for z in r["findings"]],[("Queue",8),("ConfigParser",20)])
    def test_tokenization_error_returns_no_report(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"broken.py";f.write_text('from Queue import (')
            r=run("scan",f,"--gate");self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
    def test_published_model_replay(self):
        r=run("score",Q/"weights.json",Q/"example.json")
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Q/"example-result.json").read_bytes())
    def test_genuine_grouped_report(self):
        d=json.loads((Q/"evaluation.json").read_bytes());t=d["test"]
        self.assertNotEqual(d["fit"]["split_sha256"],t["split_sha256"])
        self.assertEqual(t["files"],78);self.assertEqual(t["families"],34);self.assertGreater(t["model_correct"],t["python3_parser_correct"])
        self.assertEqual(p.split(p.label_group("email/a.py")),p.split(p.label_group("email/sub/b.py")))
    def test_bad_archive_is_rejected(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"broken.tar.gz";f.write_bytes(b"unexpected archive")
            out=Path(t)/"out";r=run("fit",f,f,out)
            self.assertEqual(r.returncode,2);self.assertFalse(out.exists())
    def test_portable_weights_are_finite(self):
        m=p.valid(json.loads((Q/"weights.json").read_bytes()))
        with self.assertRaises(ValueError):p.predict(m,["name:print","name:print"])
        m["weights"]["legacy_import"]=float("nan")
        with self.assertRaises(ValueError):p.valid(m)
