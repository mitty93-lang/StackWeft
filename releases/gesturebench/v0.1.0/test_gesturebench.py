import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import gesturebench as g
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class GestureBenchTests(unittest.TestCase):
    def setUp(self):
        self.csv=read("example.csv");self.rows=g.read_summary(self.csv);self.w=g.validate(json.loads(read("weights.json")))
    def test_cli(self):
        q=io.StringIO()
        with redirect_stdout(q):self.assertEqual(g.main(["audit",str(P/"example.csv")]),0)
        self.assertEqual(json.loads(q.getvalue()),json.loads(read("audit.json")))
    def test_six_recorded_summary_windows(self):
        self.assertEqual(len(self.rows),6)
        self.assertEqual({y for _,_,y in self.rows},set(g.LABELS))
        self.assertEqual(g.audit(self.rows,self.w)["window_count"],6)
    def test_optional_reference_not_input(self):
        x=g.audit(self.rows,self.w);y=g.audit([(t,v,None) for t,v,_ in self.rows],self.w)
        self.assertEqual([r["observational_pattern"] for r in x["windows"]],[r["observational_pattern"] for r in y["windows"]])
    def test_duplicate_id(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):g.read_summary(self.csv+self.csv.splitlines()[1]+"\n")
    def test_feature_header(self):
        with self.assertRaisesRegex(ValueError,"24 aggregate"):g.read_summary(self.csv.replace("log_rms_1","wrong",1))
    def test_nonfinite_summary(self):
        a=self.csv.splitlines();v=a[1].split(",");v[1]="NaN"
        with self.assertRaisesRegex(ValueError,"feature"):g.read_summary(a[0]+"\n"+",".join(v)+"\n")
    def test_import_reject_raw_label_header(self):
        h="time\t"+"\t".join(f"channel{i}" for i in range(1,9))+"\tclass\n"
        with self.assertRaisesRegex(ValueError,"columns"):list(g.raw_windows(io.BytesIO(h.encode()),False))
    def test_bad_model_protection(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"scaling"):g.validate(self.w)
    def test_subject_partitions(self):
        q=json.loads(read("evaluation.json"));o=q["splits"]
        self.assertEqual([o[x]["people"] for x in ("train","development","holdout")],[24,6,6])
        self.assertEqual(q["holdout"]["model"]["windows"],q["holdout"]["amplitude_centroid"]["windows"])
        self.assertEqual(len(set(z["group_sha256"] for z in o.values())),3)
    def test_canonical_fitted_files(self):
        for name in ("weights","evaluation"):
            t=read(name+".json");self.assertEqual(g.j(json.loads(t)),t)
