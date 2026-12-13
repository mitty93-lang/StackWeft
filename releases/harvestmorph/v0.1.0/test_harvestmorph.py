import copy,io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import harvestmorph as h
D=Path(__file__).parent/"verified-run"
def read(n):return (D/n).read_text(encoding="utf-8")
class HarvestMorphTests(unittest.TestCase):
    def setUp(self):
        self.text=read("example.csv");self.r=h.parse(self.text);self.w=h.validate(json.loads(read("weights.json")))
    def test_actual_audit(self):
        out=io.StringIO()
        with redirect_stdout(out):self.assertEqual(h.main(["audit",str(D/"example.csv")]),0)
        self.assertEqual(json.loads(out.getvalue()),json.loads(read("audit.json")))
    def test_batch_totals(self):
        z=h.audit(self.r,self.w)
        self.assertEqual(z["grain_rows"],8)
        self.assertEqual(set(z["batches"]),{"example-A","example-B"})
        for b in z["batches"].values():self.assertEqual(b["rows"],b["review_rows"]+sum(b["unflagged_counts"].values()))
    def test_impossible_geometry(self):
        b,k,x,y=self.r[0];x=list(x);x[3]=x[2]+1
        z=h.audit([(b,k,tuple(x),y)],self.w)["records"][0]
        self.assertIsNone(z["suggestion"]);self.assertIn("minor_axis_exceeds_major",z["review_reasons"])
    def test_duplicate_record(self):
        with self.assertRaisesRegex(ValueError,"repeated"):h.parse(self.text+self.text.splitlines()[1]+"\n")
    def test_duplicate_vector(self):
        b,g,x,y=self.r[0]
        z=h.audit(self.r+[(b,"rerun",x,y)],self.w)
        self.assertIn("repeated_measurement_vector",z["records"][0]["review_reasons"])
    def test_input_has_no_hidden_class(self):
        z=h.audit(self.r,self.w)
        u=h.audit([(b,k,x,None) for b,k,x,_ in self.r],self.w)
        self.assertEqual(z["batches"],u["batches"])
        self.assertTrue(all(r["reference"] is None for r in u["records"]))
    def test_nonfinite(self):
        src=self.text.splitlines();p=src[1].split(",");p[2]="NaN"
        with self.assertRaisesRegex(ValueError,"finite"):h.parse(src[0]+"\n"+",".join(p)+"\n")
    def test_bad_weights(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"dimensions"):h.validate(self.w)
    def test_holdout_digests_and_counts(self):
        e=json.loads(read("evaluation.json"))
        self.assertEqual(e["raw_rows"],3810)
        self.assertEqual(e["test"]["model"]["rows"],e["split"]["holdout"])
        self.assertEqual(len(e["split"]["holdout_sha256"]),64)
    def test_exposed_axis_baseline(self):
        out=io.StringIO()
        with redirect_stdout(out):self.assertEqual(h.main(["audit",str(D/"example.csv"),"--method","major-axis"]),0)
        self.assertEqual(json.loads(out.getvalue())["method"],"major-axis")
        self.assertEqual(json.loads(out.getvalue())["grain_rows"],8)
    def test_canonical_json(self):
        for n in ("weights","evaluation"):
            v=read(n+".json");self.assertEqual(h.j(json.loads(v)),v)
