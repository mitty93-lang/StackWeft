import io,json,unittest
from contextlib import redirect_stdout,redirect_stderr
from pathlib import Path
import airgapcal as m
P=Path(__file__).parent/"verified-run"
def read(n): return (P/n).read_text(encoding="utf-8")
class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.w=m.validate(json.loads(read("weights.json")))
        self.ex=json.loads(read("example.json"))
        self.fixture=read("example.csv")
    def command(self,*args):
        s=io.StringIO()
        with redirect_stdout(s): self.assertEqual(m.main(args),0)
        return json.loads(s.getvalue())
    def test_predict_command(self):
        self.assertEqual(self.command("predict",str(P/"example.json")),json.loads(read("example-result.json")))
    def test_audit_command(self):
        r=self.command("audit",str(P/"example.csv"))
        self.assertEqual(r["counts"],json.loads(read("example-audit.json")))
        self.assertEqual(r["rows"],96); self.assertEqual(len(r["records"]),96)
    def test_preserve_observed(self):
        r=m.audit(m.parse(self.fixture),self.w)
        for row in r["records"]:
            if row["state"]=="observed":
                self.assertIsNotNone(row["observed_ug_m3"])
                self.assertIsNone(row["estimated_ug_m3"])
    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"repeated"): m.parse(self.fixture+self.fixture.splitlines()[1]+"\n")
    def test_station_rejected(self):
        with self.assertRaisesRegex(ValueError,"station"): m.parse(self.fixture.replace("Aotizhongxin","Other",1))
    def test_bad_number_rejected(self):
        s=self.fixture.splitlines(); row=s[1].split(","); row[6]="nan"
        with self.assertRaisesRegex(ValueError,"Invalid value"): m.parse(s[0]+"\n"+",".join(row)+"\n")
    def test_out_of_range(self):
        x=[self.ex[k] for k in m.N]; x[0]=self.w["model"]["limits"][0][1]*2
        self.assertFalse(m.prediction(self.w["model"],x)["within_training_channel_ranges"])
        state=m.audit([("2016-04-01T00:00:00",x,None)],self.w)["records"][0]
        self.assertEqual(state["state"],"withheld_outside_training_range"); self.assertIsNone(state["estimated_ug_m3"])
    def test_blank_and_clock_gap_separate(self):
        rows=m.parse(self.fixture); x=[self.ex[k] for k in m.N];x[2]=None
        r=m.audit([rows[0],("2016-05-01T04:00:00",x,None)],self.w)
        self.assertEqual(r["records"][1]["state"],"withheld_missing_input")
        self.assertEqual(r["missing_clock_hours"],3)
    def test_weight_contract(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"coefficients"): m.validate(self.w)
    def test_canonical_number_encoding(self):
        self.assertEqual(m.j({"a":[59.0,1.125,-0.0]}),m.j({"a":[59,1.125,0]}))
        for n in ("weights","evaluation"):
            self.assertEqual(m.j(json.loads(read(n+".json"))),read(n+".json"))
    def test_frozen_split(self):
        e=json.loads(read("evaluation.json")); ss=e["splits"]
        self.assertLess(ss["train"]["last"],ss["development"]["first"])
        self.assertLess(ss["development"]["last"],ss["holdout"]["first"])
        self.assertEqual(e["holdout"]["selected"]["count"],ss["holdout"]["rows"])
        self.assertGreater(e["fit_rows"],ss["holdout"]["rows"])
