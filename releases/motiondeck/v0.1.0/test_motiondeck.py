import io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import motiondeck as m
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class MotionDeckTests(unittest.TestCase):
    def setUp(self):
        self.csv=read("example.csv");self.r=m.read_summary(self.csv);self.w=m.validate(json.loads(read("weights.json")))
    def test_cli_replay(self):
        s=io.StringIO()
        with redirect_stdout(s):self.assertEqual(m.main(["audit",str(P/"example.csv")]),0)
        self.assertEqual(json.loads(s.getvalue()),json.loads(read("audit.json")))
    def test_five_measured_classes(self):
        q=m.review(self.r,self.w)
        self.assertEqual(q["window_count"],5)
        self.assertEqual({r["reference"] for r in q["windows"]},set(m.LABELS))
    def test_reference_not_used_in_decision(self):
        a=m.review(self.r,self.w);b=m.review([(k,x,None) for k,x,_ in self.r],self.w)
        self.assertEqual([z["pattern"] for z in a["windows"]],[z["pattern"] for z in b["windows"]])
    def test_reject_duplicate_window(self):
        with self.assertRaisesRegex(ValueError,"repeated"):m.read_summary(self.csv+self.csv.splitlines()[1]+"\n")
    def test_reject_unauthorized_columns(self):
        with self.assertRaisesRegex(ValueError,"only ax"):m.desktop_extract("ax,ay,az,gx,gy,gz,ecg1\n")
    def test_nonfinite(self):
        lines=self.csv.splitlines();a=lines[1].split(",");a[1]="NaN"
        with self.assertRaisesRegex(ValueError,"summary"):m.read_summary(lines[0]+"\n"+",".join(a)+"\n")
    def test_bad_model(self):
        self.w["model"]["scale"][0]=0
        with self.assertRaisesRegex(ValueError,"scaling"):m.validate(self.w)
    def test_grouped_holdout(self):
        e=json.loads(read("evaluation.json"));s=e["splits"]
        self.assertEqual([s[k]["participants"] for k in ("train","development","test")],[6,2,2])
        self.assertEqual(len({v["group_sha256"] for v in s.values()}),3)
        self.assertEqual(s["test"]["windows"],e["holdout"]["model"]["rows"])
    def test_reject_impossible_wrist(self):
        with self.assertRaisesRegex(ValueError,"wrist"):m.wrist([1,1,1,1,1,float("inf")])
    def test_canonical_artifacts(self):
        for n in ("weights","evaluation"):
            v=read(n+".json");self.assertEqual(m.j(json.loads(v)),v)
