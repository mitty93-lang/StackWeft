import csv,io,json,subprocess,sys,unittest
from pathlib import Path
import meterbend as m
P=Path(__file__).resolve().parent
V=P/"verified-run"
class MeterBend(unittest.TestCase):
    def setUp(self):
        self.csv=(V/"example.csv").read_text()
        self.w=json.loads((V/"weights.json").read_text())
        self.rows=m.parse(self.csv)
    def cmd(self,*args):
        return subprocess.run([sys.executable,str(P/"meterbend.py"),*map(str,args)],capture_output=True,text=True,check=False)
    def test_prediction_fixture(self):
        a=m.predict(m.load_weights(self.w),self.rows)
        b=json.loads((V/"example-result.json").read_text())
        self.assertEqual(a,b)
        self.assertEqual(len(a),44)
    def test_cli_replay(self):
        r=self.cmd(V/"example.csv")
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(r.stdout,self.cmd(V/"example.csv").stdout)
        self.assertEqual(json.loads(r.stdout)["scored_rows"],44)
    def test_baseline_is_selectable(self):
        r=self.cmd(V/"example.csv","--method","baseline")
        self.assertEqual(r.returncode,0,r.stderr)
        a=json.loads(r.stdout)
        self.assertEqual(a["method"],"baseline")
        self.assertEqual(a["results"],m.predict(self.w,self.rows,"baseline"))
    def test_review_csv(self):
        r=self.cmd(V/"example.csv","--format","csv","--review-only")
        self.assertEqual(r.returncode,0,r.stderr)
        a=list(csv.DictReader(io.StringIO(r.stdout)))
        b=[row for row in m.predict(self.w,self.rows) if row["review"]]
        self.assertEqual([x["timestamp"] for x in a],[x["timestamp"] for x in b])
    def test_duplicate_and_nonfinite_rejected(self):
        lines=self.csv.splitlines()
        with self.assertRaises(ValueError):m.parse("\n".join(lines[:2]+lines[1:]))
        with self.assertRaises(ValueError):m.parse(self.csv.replace(lines[2],lines[2].split(",")[0]+",NaN"))
    def test_deleted_predecessors_reset(self):
        raw=self.rows[:15]+self.rows[22:]
        first=list(m.vectors(raw))
        self.assertEqual(first[3][0],self.rows[34][0])
    def test_no_future_influence(self):
        a=m.predict(self.w,self.rows[:-1]); b=m.predict(self.w,self.rows)
        self.assertEqual(a,b[:-1])
    def test_review_spacing(self):
        a=m.predict(self.w,self.rows)
        indexes=[i for i,r in enumerate(a) if r["review"]]
        self.assertTrue(all(a-b>=m.HOLD_OFF+1 for a,b in zip(indexes[1:],indexes)))
    def test_rights_and_holdout(self):
        e=json.loads((V/"evaluation.json").read_text())
        groups=[set(e["splits"][k]["files"]) for k in ("train","validation","test")]
        self.assertFalse(any(groups[i]&groups[j] for i in range(3) for j in range(i+1,3)))
        self.assertEqual(len(e["source_sha256"]),10)
        self.assertTrue((P/"LICENSE-NAB").is_file())
