import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
import agendacue as a
HERE=Path(__file__).resolve().parent
Q=HERE/"verified-run"
def load(n):return json.loads((Q/(n+".json")).read_text())
def cli(*p): return subprocess.run([sys.executable,"-B",str(HERE/"agendacue.py"),*map(str,p)],text=True,capture_output=True)
class Tests(unittest.TestCase):
    def test_real_cli_model_regression(self):
        r=cli("queue",Q/"example.csv","--policy","model")
        self.assertEqual(r.returncode,0,r.stderr); self.assertEqual(json.loads(r.stdout),load("example-result"))
        self.assertEqual(json.loads(r.stdout)["review_count"],3)
    def test_baseline_default(self):
        r=cli("queue",Q/"example.csv")
        self.assertEqual(r.returncode,0,r.stderr); data=json.loads(r.stdout)
        self.assertEqual(data["policy"],"punctuation")
        self.assertTrue(all("?" in x["text"] for x in data["review_queue"]))
    def test_bad_rows_fail_closed(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"bad.csv"
            for header,rows in [
                ("id,speaker,start,end,text","aaa,B,51,38,Who?\n"),
                ("id,speaker,start,end,text","aaa,B,10,33,Who?\naaa,C,39,40,Who?\n"),
                ("id,speaker,start,end,text","aaa,B,nan,33,Who?\n"),
                ("id,id,speaker,start,end","aaa,B,10,33,Who?\n")]:
                p.write_text(header+"\n"+rows)
                r=cli("queue",p); self.assertEqual(r.returncode,2); self.assertEqual(r.stdout,"")
    def test_portable_weights(self):
        model=a.validate(load("weights"))
        self.assertEqual(len(model["weights"]),len(a.FEATURES))
        model["weights"]["arbitrary"] = 0.2
        with self.assertRaises(ValueError):a.validate(model)
    def test_group_isolation_and_metric_accounting(self):
        data=load("evaluation")
        groups={k:set(v["families"]) for k,v in data.items()}
        for cut,s in groups.items():
            self.assertEqual({a.split_for(x) for x in s},{cut})
        self.assertEqual(sum(map(len,groups.values())),len(set.union(*groups.values())))
        self.assertEqual(data["test"]["rows"],27662)
        for v in data.values():
            for name in ("model","punctuation","always_no","stripped_punctuation_model"):
                m=v[name]; self.assertEqual(sum(m[k] for k in ("tp","tn","fp","fn")),v["rows"])
                self.assertEqual(m["tp"]+m["fn"],v["positives"])
    def test_wrong_source_cli(self):
        with TemporaryDirectory() as temp:
            p=Path(temp)/"bad.zip"; p.write_text("not the source")
            r=cli("fit",p,Path(temp)/"out")
            self.assertEqual(r.returncode,2); self.assertIn("SHA-256",r.stderr)
            self.assertFalse((Path(temp)/"out").exists())
    def test_context_and_ranking_exact(self):
        q=load("example-result")["review_queue"]
        lookup={r["id"]:r for r in load("example")}
        self.assertEqual(sorted(q,key=lambda r:(-r["margin"],r["start"],r["id"])),q)
        for r in q:
            self.assertEqual(r["text"],lookup[r["id"]]["text"])
            self.assertEqual(r["speaker"],lookup[r["id"]]["speaker"])
            self.assertEqual(r["start"],float(lookup[r["id"]]["start"]))
