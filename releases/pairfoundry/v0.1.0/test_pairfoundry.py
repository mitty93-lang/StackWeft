from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import pairfoundry as p
HERE=Path(__file__).resolve().parent
Q=HERE/"verified-run"
def call(*args):
    return subprocess.run([sys.executable,"-B",str(HERE/"pairfoundry.py"),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_real_pairs_cli(self):
        out=call("pairs",Q/"example.csv")
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(out.stdout,(Q/"pairs-example.jsonl").read_bytes())
        for v in json.loads(out.stdout)["pairs"]:self.assertGreater(v["gap_thousandths"],250)
    def test_real_scoring_cli(self):
        out=call("score",Q/"weights.json",Q/"example.json")
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(out.stdout,(Q/"example-result.json").read_bytes())
    def test_generic_columns_and_no_id_emission(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"real-schema-test.csv";f.write_text("row_id,cedar,maple,oak\nignore-me,2.100,3,2.100\n")
            r=call("pairs",f,"--columns","cedar","maple","oak")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertNotIn(b"ignore-me",r.stdout)
            self.assertEqual([(v["preferred"],v["other"]) for v in json.loads(r.stdout)["pairs"]],[("maple","cedar"),("maple","oak")])
    def test_strict_gap_boundary(self):
        self.assertEqual(list(p.pairs((0,250),250,names=("a","b"))),[])
        self.assertEqual(list(p.pairs((0,251),250,names=("a","b")))[0]["preferred"],"b")
    def test_dedup_keeps_same_profile_in_one_split(self):
        r=[(0,500),(500,0),(0,500)]
        a=list(p.export(r,0,("a","b")));b=list(p.export(reversed(r),0,("a","b")))
        self.assertEqual(a,b);self.assertEqual(len(a),2)
        self.assertEqual(len({q["profile_fingerprint"] for q in a}),2)
    def test_bad_input_fails_without_partial_stdout(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"bad.csv"
            for text in ("row_id,a,b\nx,2,3\nx,3,2\n","row_id,a,b\nx,2,3\ny,NaN,2\n","row_id,a,b\nx,2.0001,3\n"):
                f.write_text(text)
                r=call("pairs",f,"--columns","a","b")
                self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
    def test_source_hash_reject(self):
        with TemporaryDirectory() as t:
            f=Path(t)/"bad.zip";f.write_bytes(b"not a released dataset")
            dest=Path(t)/"results";r=call("fit",f,dest)
            self.assertEqual(r.returncode,2);self.assertFalse(dest.exists())
    def test_persisted_benchmark(self):
        e=json.loads((Q/"evaluation.json").read_bytes())
        self.assertEqual(e["fit_profiles"]+e["holdout_profiles"],e["distinct_profiles"])
        self.assertEqual(e["distinct_profiles"]+e["exact_duplicate_rows_removed"],e["source_rows"])
        self.assertNotEqual(e["fit_sha256"],e["holdout_sha256"])
        self.assertGreater(e["fitted_correct"],e["category_mean_correct"])
        self.assertLess(e["fitted_mae"],e["category_mean_mae"])
    def test_strict_scoring_shape(self):
        model=p.validate(json.loads((Q/"weights.json").read_bytes()))
        with self.assertRaises(ValueError):p.predict(model,[1,2,3,4,float("nan")])
        model["weights"][0][1]=float("nan")
        with self.assertRaises(ValueError):p.validate(model)
