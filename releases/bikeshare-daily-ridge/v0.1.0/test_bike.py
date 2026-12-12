# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path
from inference import ATTR,features,fingerprint,load,metrics,read,replay,split
BASE=Path(__file__).resolve().parent
R=BASE/"verified-run"


class Bike(unittest.TestCase):
    def setUp(self):
        self.report=json.loads((R/"evaluation.json").read_bytes())
        self.rows=read(R/"daily.csv")

    def test_chronology_no_future_counts(self):
        actual=dict((d.isoformat(),i) for i,(d,_) in enumerate(self.rows))
        data=split(self.rows)
        for k,rows in data.items():
            self.assertEqual(fingerprint(rows),self.report["splits"][k]["sha256"])
            for ds,past,target in rows:
                i=actual[ds]
                self.assertEqual(past,[y for _,y in self.rows[i-7:i]])
                self.assertEqual(target,self.rows[i][1])
        self.assertLess(data["train"][-1][0],data["validation"][0][0])
        self.assertLess(data["validation"][-1][0],data["test"][0][0])

    def test_pinned_data(self):
        self.assertEqual(len(self.rows),731)
        self.assertEqual(hashlib.sha256((R/"daily.csv").read_bytes()).hexdigest(),self.report["data_sha256"])

    def test_metrics_and_no_promotion(self):
        x=replay(R); y=metrics(split(self.rows)["test"],lambda _,p:p[-1])
        self.assertEqual(x,self.report["model"])
        self.assertEqual(y,self.report["baseline"]["test"])
        self.assertGreater(x["test"]["mae"],y["mae"])

    def test_weight_validation(self):
        self.assertEqual(load(R/"weights.json")["attribution"],ATTR)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"w.json");p.write_text('{"schema":1,"schema":2}')
            with self.assertRaises(ValueError):load(p)

    def test_bad_input(self):
        day=self.rows[-1][0].isoformat()
        past=[v for _,v in self.rows[-8:-1]]
        for d,p in ((day,past[:6]),(day,past[:6]+[True]),("2012-13-01",past)):
            with self.subTest(d=d,p=p),self.assertRaises(ValueError):features(d,p,False)

    def test_public_cli_and_baseline(self):
        x=json.loads((R/"example.json").read_bytes())
        cmd=[sys.executable,str(BASE/"inference.py"),str(R/"weights.json"),str(R/"example.json")]
        q=subprocess.run(cmd,check=True,text=True,capture_output=True)
        self.assertEqual(json.loads(q.stdout)["estimated_rentals"],6826.845711)
        self.assertIn(ATTR,q.stderr)
        b=subprocess.run([*cmd,"--persistence"],check=True,text=True,capture_output=True)
        self.assertEqual(json.loads(b.stdout)["estimated_rentals"],x["previous_seven_rentals"][-1])
