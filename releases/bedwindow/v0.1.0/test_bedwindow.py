from pathlib import Path
from decimal import Decimal
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import bedwindow as b
H=Path(__file__).resolve().parent;Q=H/"verified-run"
def cli(*a):return subprocess.run([sys.executable,"-B",str(H/"bedwindow.py"),*map(str,a)],capture_output=True)
def load(n):return json.loads((Q/(n+".json")).read_bytes())
def audited(path,*extra):return cli("audit",path,"2024-04-06","2024-04-27","--state","IA","--state","IL","--threshold","72",*extra)
class Tests(unittest.TestCase):
    def test_real_archival_audit(self):
        r=audited(Q/"audit-example.csv");self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,(Q/"audit-result.json").read_bytes());p=json.loads(r.stdout)
        self.assertEqual(p["complete_weeks"],3)
        self.assertNotIn("weighted_percent",p["weeks"][2]);self.assertEqual(p["weeks"][2]["missing_or_unusable"],["IA","IL"])
    def test_independent_weighted_calculation(self):
        d,_=b.read(Q/"audit-example.csv");w=b.week("2024-04-06");a1,b1=d["IA"][w];a2,b2=d["IL"][w]
        expected=Decimal(100)*(b1+b2)/(a1+a2)
        self.assertAlmostEqual(float(expected),load("audit-result")["weeks"][0]["weighted_percent"],7)
    def test_bad_and_duplicate_rows_fail_without_report(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"bad.csv"
            for x in ("IA,2024-04-06,8,9\n","IA,2024-04-06,8,7\nIA,2024-04-06,8,7\n","IA,2024-04-06,NaN,1\n"):
                p.write_text("state,week_ending,staffed,occupied\n"+x)
                r=audited(p);self.assertEqual(r.returncode,2);self.assertEqual(r.stdout,b"")
    def test_missing_state_fails_closed_at_week_level(self):
        r=audited(Q/"audit-example.csv","--state","MO")
        self.assertEqual(r.returncode,0,r.stderr);p=json.loads(r.stdout);self.assertEqual(p["complete_weeks"],0)
        self.assertTrue(all("weighted_percent" not in w and "MO" in w["missing_or_unusable"] for w in p["weeks"]))
    def test_scoring_replay(self):
        r=cli("score",Q/"weights.json",Q/"example.json")
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(Q/"example-result.json").read_bytes())
    def test_genuine_fixture_full_refit(self):
        with TemporaryDirectory() as t:
            dest=Path(t)/"trained";r=cli("fit",Q/"source-projection.csv",dest)
            self.assertEqual(r.returncode,0,r.stderr)
            for fn in ["weights.json","evaluation.json","example.json","example-result.json"]:
                self.assertEqual((dest/fn).read_bytes(),(Q/fn).read_bytes())
    def test_source_gate_blocks_work(self):
        with TemporaryDirectory() as t:
            p=Path(t)/"invalid.csv";p.write_text("no")
            self.assertEqual(cli("fit",p,Path(t)/"out").returncode,2)
            self.assertEqual(cli("project",p,Path(t)/"out").returncode,2)
            self.assertFalse((Path(t)/"out").exists())
    def test_metrics_temporal_cuts(self):
        e=load("evaluation")
        self.assertLess(e["fit"]["last"],e["validation"]["first"]);self.assertLess(e["validation"]["last"],e["test"]["first"])
        t=e["test"]["mae_percentage_points"]
        self.assertEqual(e["test"]["count"],308)
        self.assertLess(t["historical_model_percent"],min(t["last_four_week_mean_percent"],t["previous_week_percent"]))
    def test_strict_feature_and_model_validation(self):
        m=b.validate(load("weights"))
        with self.assertRaises(ValueError):b.predict(m,"CA",[70,70,70,70])
        with self.assertRaises(ValueError):b.predict(m,"IA",[70,70,70,float("nan")])
        m["weights"]["IA"][0]=float("inf")
        with self.assertRaises(ValueError):b.validate(m)
