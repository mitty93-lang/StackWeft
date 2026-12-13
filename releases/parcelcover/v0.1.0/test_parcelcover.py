import csv,io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import parcelcover as p
D=Path(__file__).parent/"verified-run"
def read(n):return (D/n).read_text(encoding="utf-8")
class TestRelease(unittest.TestCase):
    def setUp(self):
        self.w=p.validate(json.loads(read("weights.json")))
        self.raw=read("example.csv");self.cols,self.rows=p.parse(self.raw,self.w["features"])
    def test_audit_cli(self):
        v=io.StringIO()
        with redirect_stdout(v):self.assertEqual(p.main(["audit",str(D/"example.csv")]),0)
        expected=json.loads(read("audit.json"))
        self.assertEqual(json.loads(v.getvalue()),expected)
        self.assertEqual(expected["rows"],9)
        self.assertEqual(expected["accepted_rows"]+expected["review_rows"],9)
    def test_unlabeled(self):
        f=io.StringIO();writer=csv.writer(f)
        writer.writerows([r[1:] for r in csv.reader(io.StringIO(self.raw))])
        _,q=p.parse(f.getvalue(),self.cols)
        self.assertTrue(all(y is None for _,_,y in q))
        self.assertEqual(p.inventory(q,self.w,.08)["accepted_class_counts"],p.inventory(self.rows,self.w,.08)["accepted_class_counts"])
    def test_repeat_marked(self):
        w=p.inventory(self.rows+self.rows[:1],self.w,.08)
        self.assertIn("repeated_measurements",w["segments"][0]["review_reasons"])
        self.assertIn("repeated_measurements",w["segments"][-1]["review_reasons"])
    def test_changed_header(self):
        with self.assertRaisesRegex(ValueError,"header"):p.parse(self.raw.replace("BrdIndx","wrong",1),self.cols)
    def test_nonfinite(self):
        s=self.raw.splitlines();r=s[1].split(",");r[2]="nan"
        with self.assertRaisesRegex(ValueError,"nonfinite"):p.parse(s[0]+"\n"+",".join(r)+"\n",self.cols)
    def test_class_counts(self):
        q=p.inventory(self.rows,self.w,.08)
        self.assertEqual(len(q["accepted_class_counts"]),9)
        self.assertEqual(sum(q["accepted_class_counts"].values()),q["accepted_rows"])
    def test_margin_validation(self):
        with self.assertRaisesRegex(ValueError,"margin"):p.inventory(self.rows,self.w,float("nan"))
    def test_invalid_weights(self):
        model=self.w["model"];model["indices"][0]=-1
        with self.assertRaisesRegex(ValueError,"configuration"):p.validate(self.w)
    def test_frozen_holdout(self):
        e=json.loads(read("evaluation.json"));q=e["holdout"]
        self.assertEqual(e["raw_official_holdout_rows"]-e["cross_split_exact_removed"],q["model"]["rows"])
        self.assertEqual(len(e["split"]["holdout_sha256"]),64)
        self.assertEqual(sum(sum(r.values()) for r in q["model"]["confusion"].values()),q["model"]["rows"])
    def test_canonical_weights(self):
        for n in ("weights","evaluation"):
            q=read(n+".json");self.assertEqual(p.j(json.loads(q)),q)
