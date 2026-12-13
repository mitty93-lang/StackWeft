import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import stockpulse as p
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class StockPulseTests(unittest.TestCase):
    def setUp(self):
        self.raw=read("example.csv");self.data=p.parse(self.raw);self.w=p.validate(json.loads(read("weights.json")))
    def test_cli_audit(self):
        f=io.StringIO()
        with redirect_stdout(f):self.assertEqual(p.main(["audit",str(P/"example.csv")]),0)
        self.assertEqual(json.loads(f.getvalue()),json.loads(read("audit.json")))
    def test_known_issue_fence(self):
        self.assertEqual(p.audit(self.data,self.w)["target_week"],41)
        with self.assertRaisesRegex(ValueError,"issue week"):p.audit(self.data,self.w,48)
    def test_future_values_not_used(self):
        x={k:v+(999999,) for k,v in self.data.items()}
        self.assertEqual(p.audit(self.data,self.w,40),p.audit(x,self.w,40))
    def test_blank_and_zero_differ(self):
        k=next(iter(self.data));r=self.data[k]
        a=p.audit({k:r[:-1]+(None,)},self.w)["rows"][0]
        b=p.audit({k:r[:-1]+(0,)},self.w)["rows"][0]
        self.assertIsNone(a["modeled_purchased_units"]);self.assertIsNotNone(b["modeled_purchased_units"])
        self.assertEqual(a["missing_through_issue"],1);self.assertEqual(b["missing_through_issue"],0)
    def test_duplicate_sku_error(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):p.parse(self.raw+self.raw.splitlines()[1]+"\n")
    def test_week_order_and_negative(self):
        with self.assertRaisesRegex(ValueError,"noncontiguous"):p.parse(self.raw.replace(",W8,",",W42,",1))
        lines=self.raw.splitlines();row=lines[1].split(",");row[1]="-100"
        with self.assertRaisesRegex(ValueError,"nonnegative"):p.parse(lines[0]+"\n"+",".join(row)+"\n")
    def test_full_horizon_columns_are_ignored(self):
        cols=["Product_Code"]+[f"W{i}" for i in range(52)]+["MIN","MAX"]+[f"Normalized {i}" for i in range(52)]
        sample=next(iter(self.data.values()));prior=list(sample)+list(sample[:11])
        line=["open-id"]+list(map(str,prior))+["NO MODEL ACCESS"]*54
        self.assertEqual(p.parse(",".join(cols)+"\n"+",".join(line)+"\n")["open-id"],tuple(prior))
    def test_bad_model(self):
        self.w["model"]["fallback"][0]=-1
        with self.assertRaisesRegex(ValueError,"totals"):p.validate(self.w)
    def test_chronology_and_pairs(self):
        e=json.loads(read("evaluation.json"))
        self.assertLess(max(e["fixed_fit_targets"]),min(e["development_targets"]))
        self.assertLess(max(e["development_targets"]),min(e["holdout_targets"]))
        self.assertTrue(all(x["pairs"]==e["products"]*11 for x in e["holdout"].values()))
    def test_json_bytes(self):
        for n in ("weights","evaluation"):
            t=read(n+".json");self.assertEqual(p.j(json.loads(t)),t)
