import csv,json,math,subprocess,sys,unittest
from pathlib import Path
from inference import predict
ROOT=Path(__file__).resolve().parent
RUN=ROOT/"verified-run"
def load(name): return json.loads((RUN/(name+".json")).read_text())

class CoilChecks(unittest.TestCase):
    def test_actual_inference(self):
        ex=load("example-result")
        self.assertEqual(predict(load("weights"),ex["input"]),ex["prediction"])

    def test_entrypoint(self):
        out=subprocess.run([sys.executable,str(ROOT/"inference.py"),str(RUN/"example.json")],capture_output=True,text=True)
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(json.loads(out.stdout)["estimated_MW"],load("example-result")["prediction"])

    def test_pair_metrics(self):
        with (RUN/"paired-holdout.csv").open() as f:
            rows=list(csv.DictReader(f))
        scores=load("evaluation")
        self.assertEqual(len({r["case_id"] for r in rows}),scores["test_rows"])
        for field,k in (("baseline","linear_test"),("candidate","test")):
            e=[abs(float(r[field])-float(r["observed"])) for r in rows]
            self.assertAlmostEqual(sum(e)/len(e),scores[k]["mae_MW"],places=7)
            self.assertAlmostEqual(math.sqrt(sum(v*v for v in e)/len(e)),scores[k]["rmse_MW"],places=7)

    def test_rejects_missing_feature(self):
        row=load("example")
        del row["AT"]
        with self.assertRaises(ValueError):
            predict(load("weights"),row)

    def test_rejects_out_of_range(self):
        row=load("example")
        row["AT"]=1000
        with self.assertRaises(ValueError):
            predict(load("weights"),row)

    def test_rejects_nonfinite(self):
        row=load("example")
        row["AP"]=float("nan")
        with self.assertRaises(ValueError):
            predict(load("weights"),row)
