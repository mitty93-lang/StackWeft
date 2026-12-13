import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import coursepulse as c
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class CoursePulseTests(unittest.TestCase):
    def setUp(self):
        self.example=read("example.csv");self.r=c.parse(self.example);self.w=c.validate(json.loads(read("weights.json")))
    def test_actual_cli(self):
        s=io.StringIO()
        with redirect_stdout(s):self.assertEqual(c.main(["audit",str(P/"example.csv")]),0)
        self.assertEqual(json.loads(s.getvalue()),json.loads(read("audit.json")))
    def test_two_course_presentations(self):
        r=c.audit(self.r,self.w)
        self.assertEqual(r["course_presentations"],2)
        self.assertEqual(r["forecasts"],2)
        self.assertTrue(all(x["target_week"]==4 for x in r["records"]))
    def test_no_lookahead(self):
        a={k:dict(v,**{}) for k,v in self.r.items()}
        for v in a.values():v[28]=987654321
        self.assertEqual(c.audit(a,self.w,3),c.audit(self.r,self.w))
    def test_blank_day_vs_observed_zero(self):
        k=next(iter(self.r));x=dict(self.r[k]);del x[8]
        a=c.audit({k:x},self.w)["records"][0]
        self.assertEqual(a["missing_days"],[8]);self.assertIsNone(a["modeled_clicks"])
        x[8]=0;b=c.audit({k:x},self.w)["records"][0]
        self.assertEqual(b["missing_days"],[]);self.assertIsNotNone(b["modeled_clicks"])
    def test_duplicate_aggregate(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):c.parse(self.example+self.example.splitlines()[1]+"\n")
    def test_reject_individual_schema(self):
        with self.assertRaisesRegex(ValueError,"aggregate"):c.parse("course,presentation,day,clicks,id_student\nAAA,2014J,1,50,1234\n")
    def test_negative_total_invalid(self):
        with self.assertRaisesRegex(ValueError,"contract"):c.parse("course,presentation,day,clicks\nAAA,2014J,1,-1\n")
    def test_bad_model(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"coefficients"):c.validate(self.w)
    def test_frozen_cohort_split(self):
        e=json.loads(read("evaluation.json"));s=e["splits"]
        self.assertTrue(set(s["train"]["runs"]).isdisjoint(s["holdout"]["runs"]))
        self.assertTrue(set(s["development"]["runs"]).isdisjoint(s["holdout"]["runs"]))
        self.assertTrue(all(k.endswith("2014J") for k in s["holdout"]["runs"]))
    def test_canonical_no_float_drift(self):
        for n in ("weights","evaluation"):
            r=read(n+".json");self.assertEqual(c.j(json.loads(r)),r)
