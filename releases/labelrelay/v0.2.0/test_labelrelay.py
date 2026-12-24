import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import labelrelay as l
R=l.RUN

class TestLabelRelay(unittest.TestCase):
    def cli(self,*args):
        return subprocess.run([sys.executable,"-B",str(R.parent/"labelrelay.py"),*map(str,args)],capture_output=True,text=True)

    def tstfile(self,d,n,x):
        p=Path(d)/n;p.write_text(l.encode(x),encoding="utf-8");return p

    def test_queue(self):
        p=self.cli("queue",R/"example.json")
        self.assertEqual((p.returncode,p.stdout),(0,(R/"example-queue.json").read_text()))
        q=json.loads(p.stdout);self.assertTrue(q["analysis_only"])
        self.assertNotIn("labels",q)
        self.assertEqual([x["margin"] for x in q["items"]],sorted(x["margin"] for x in q["items"]))

    def test_finalize(self):
        p=self.cli("finalize",*(R/(n+".json") for n in ("example","example-queue","example-decisions")))
        self.assertEqual((p.returncode,p.stdout),(0,(R/"example-labels.json").read_text()))
        self.assertEqual(len(json.loads(p.stdout)["unresolved"]),4)

    def test_incomplete_fail_gate(self):
        p=self.cli("finalize",*(R/(n+".json") for n in ("example","example-queue","example-decisions")),"--require-complete")
        self.assertEqual(p.returncode,3)
        self.assertEqual(len(json.loads(p.stdout)["labels"]),8)

    def test_complete_gate(self):
        with tempfile.TemporaryDirectory() as t:
            d=l.read(R/"example-decisions.json")
            d["items"]+=[{"id":x,"digit":0} for x in l.read(R/"example-labels.json")["unresolved"]]
            p=self.cli("finalize",R/"example.json",R/"example-queue.json",self.tstfile(t,"complete",d),"--require-complete")
            self.assertEqual(p.returncode,0);self.assertFalse(json.loads(p.stdout)["unresolved"])

    def test_reject_modified_suggestion(self):
        with tempfile.TemporaryDirectory() as t:
            d=l.read(R/"example-queue.json");d["items"][0]["suggested_digit"]=(d["items"][0]["suggested_digit"]+1)%10
            p=self.cli("finalize",R/"example.json",self.tstfile(t,"tampered",d),R/"example-decisions.json")
            self.assertEqual(p.returncode,2)

    def test_reject_wrong_queue_decisions(self):
        with tempfile.TemporaryDirectory() as t:
            d=l.read(R/"example-decisions.json");d["queue_id"]="0"*64
            p=self.cli("finalize",R/"example.json",R/"example-queue.json",self.tstfile(t,"wrong",d))
            self.assertEqual(p.returncode,2)

    def test_reject_duplicate_or_unknown_decision(self):
        with tempfile.TemporaryDirectory() as t:
            old=l.read(R/"example-decisions.json")
            for r in (old["items"][0],{"id":"absent","digit":2},{"id":"uci-heldout-09","digit":True}):
                d={**old,"items":[*old["items"],r]}
                p=self.cli("finalize",R/"example.json",R/"example-queue.json",self.tstfile(t,"bad",d))
                self.assertEqual(p.returncode,2)

    def test_reject_invalid_coordinates(self):
        with tempfile.TemporaryDirectory() as t:
            x=l.read(R/"example.json")
            x["items"][0]["coordinates"][0]=101
            self.assertEqual(self.cli("queue",self.tstfile(t,"bad",x)).returncode,2)

    def test_reject_duplicate_cases(self):
        with tempfile.TemporaryDirectory() as t:
            x=l.read(R/"example.json")
            x["items"].append(x["items"][0])
            self.assertEqual(self.cli("queue",self.tstfile(t,"bad",x)).returncode,2)

    def test_weight_contract_and_split(self):
        w,h=l.load_weights(R/"weights.json");self.assertEqual(set(w["models"]),set(l.MODES))
        e=l.read(R/"evaluation.json")
        self.assertEqual(e["selected"],max(l.MODES,key=lambda m:(e["development_scores"][m]["top1"],-l.MODES.index(m))))
        self.assertEqual(e["heldout_scores"][e["selected"]]["rows"],e["heldout"])
        self.assertEqual(e["fit"]+e["development"],e["train"])
        self.assertEqual((e["raw_train"],e["raw_test"]),(7494,3498))
        self.assertEqual(e["source_digest"],"1e02bea023613c2b11c9492f6f34caf975420455934f3527d270cee9a1f03b64")

    def test_corrupt_weight(self):
        with tempfile.TemporaryDirectory() as t:
            d=l.read(R/"weights.json")
            d["models"]["eight"]["0"][0].pop()
            self.assertEqual(self.cli("queue",R/"example.json","--weights",self.tstfile(t,"bad",d)).returncode,2)

    def test_model_labels_not_auto_confirmed(self):
        w,wh=l.load_weights(R/"weights.json");x=l.read(R/"example.json");q=l.queue(x,w,wh)
        d={"schema":"labelrelay.decisions.v1","queue_id":q["queue_id"],"items":[]};r=l.finalize(x,w,wh,q,d)
        self.assertEqual(r["labels"],[]);self.assertEqual(len(r["unresolved"]),12)

    def test_duplicate_filter(self):
        x=(0,)*16;y=(1,)*16
        self.assertEqual(l.unique([(x,0),(x,1),(y,1),(y,1)]),[(y,1)])

if __name__=="__main__":
    unittest.main()

