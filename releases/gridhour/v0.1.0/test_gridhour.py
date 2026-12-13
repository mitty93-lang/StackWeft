import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import gridhour as g
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class GridHourTests(unittest.TestCase):
    def setUp(self):
        self.raw=read("example.csv"); self.rows=g.parse(self.raw);self.w=g.validate(json.loads(read("weights.json")))
    def cli(self,*argv):
        s=io.StringIO()
        with redirect_stdout(s): self.assertEqual(g.main(argv),0)
        return json.loads(s.getvalue())
    def test_forecast_cli(self):
        self.assertEqual(self.cli("forecast",str(P/"example.csv")),json.loads(read("forecast.json")))
    def test_audit_cli(self):
        a=self.cli("audit",str(P/"example.csv"));self.assertEqual(a,json.loads(read("audit.json")))
        self.assertEqual(a["rows"],145);self.assertEqual(a["missing_10_minute_slots"],0)
    def test_duplicate(self):
        with self.assertRaisesRegex(ValueError,"repeated"):g.parse(self.raw+self.raw.splitlines()[1]+"\n")
    def test_nonnumeric(self):
        a=self.raw.splitlines();b=a[1].split(",");b[-1]="nan"
        with self.assertRaisesRegex(ValueError,"nonfinite"):g.parse(a[0]+"\n"+",".join(b)+"\n")
    def test_bad_header(self):
        with self.assertRaisesRegex(ValueError,"header"):g.parse(self.raw.replace("DateTime","datetime",1))
    def test_repeated_clock_gap(self):
        q=dict(self.rows); mid=next(iter(q))+g.dt.timedelta(minutes=10);del q[mid]
        self.assertEqual(g.audit(q)["missing_10_minute_slots"],1)
    def test_missing_lag_and_wrong_issue(self):
        t=next(reversed(self.rows));q=dict(self.rows);del q[t-23*g.HOUR]
        with self.assertRaisesRegex(ValueError,"missing required"):g.forecast(q,self.w)
        with self.assertRaisesRegex(ValueError,"whole hour"):g.forecast(self.rows,self.w,(t-g.dt.timedelta(minutes=10)).isoformat())
    def test_future_invariance(self):
        t=next(reversed(self.rows));q=dict(self.rows);q[t+g.HOUR]=q[t]
        self.assertEqual(g.forecast(self.rows,self.w),g.forecast(q,self.w,t.isoformat()))
    def test_bad_weight(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"invalid coefficients"):g.validate(self.w)
    def test_holdout_and_codec(self):
        e=json.loads(read("evaluation.json"));s=e["splits"]
        self.assertLess(s["train"]["last"],s["development"]["first"])
        self.assertLess(s["development"]["last"],s["holdout"]["first"])
        self.assertEqual(e["holdout"]["model"]["records"],s["holdout"]["records"])
        for n in ("weights","evaluation"):self.assertEqual(g.j(json.loads(read(n+".json"))),read(n+".json"))
