import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import sonarledger as s
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class SonarLedgerTests(unittest.TestCase):
    def setUp(self):
        self.raw=read("example.csv");self.x=s.parse(self.raw);self.w=s.validate(json.loads(read("weights.json")))
    def test_cli_audit(self):
        output=io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(s.main(["audit",str(P/"example.csv")]),0)
        self.assertEqual(json.loads(output.getvalue()),json.loads(read("audit.json")))
    def test_patterns_are_descriptive(self):
        q=s.review(self.x,self.w)
        self.assertEqual(q["rows"],4)
        self.assertTrue(all(k["pattern"].endswith("_pattern") for k in q["records"]))
        self.assertEqual(q["rows"],q["flagged_rows"]+sum(q["unflagged_pattern_counts"].values()))
    def test_wrong_width(self):
        with self.assertRaisesRegex(ValueError,"24 channels"):s.parse("1,2,3")
    def test_nonfinite(self):
        z=self.raw.splitlines()[0].split(",");z[0]="NaN"
        with self.assertRaisesRegex(ValueError,"range"):s.parse(",".join(z))
    def test_unknown_ref(self):
        z=self.raw.splitlines()[0].split(",");z[-1]="Not-A-Reference"
        with self.assertRaisesRegex(ValueError,"unknown"):s.parse(",".join(z))
    def test_unlabeled(self):
        lines=[",".join(r.split(",")[:24]) for r in self.raw.splitlines()]
        q=s.review(s.parse("\n".join(lines)),self.w)
        self.assertTrue(all(x["reference"] is None for x in q["records"]))
        self.assertEqual(q["unflagged_pattern_counts"],s.review(self.x,self.w)["unflagged_pattern_counts"])
    def test_duplicate_and_range(self):
        i,x,y=self.x[0];q=s.review([self.x[0],self.x[0],(i,tuple([500.]+list(x[1:])),y)],self.w)
        self.assertIn("repeated_vector",q["records"][0]["review_reasons"])
        self.assertIn("outside_fit_ranges",q["records"][-1]["review_reasons"])
        self.assertIn(1,q["records"][-1]["outside_channels"])
    def test_invalid_model(self):
        self.w["limits"][0]=[2,1]
        with self.assertRaisesRegex(ValueError,"bounds"):s.validate(self.w)
    def test_holdout_embargo(self):
        e=json.loads(read("evaluation.json"));z=e["splits"]
        self.assertEqual(e["embargo_records"],240)
        self.assertGreaterEqual(z["development"]["first"]-z["train"]["last"],121)
        self.assertGreaterEqual(z["holdout"]["first"]-z["development"]["last"],121)
        self.assertEqual(z["holdout"]["records"],e["holdout"]["model"]["records"])
    def test_exact_json(self):
        for f in ("weights","evaluation"):
            text=read(f+".json");self.assertEqual(text,s.j(json.loads(text)))
