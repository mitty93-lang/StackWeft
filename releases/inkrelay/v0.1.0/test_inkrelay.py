import copy,io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import inkrelay as i
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class InkRelayTests(unittest.TestCase):
    def setUp(self):
        self.q=json.loads(read("example.json"));self.w=i.validate(json.loads(read("weights.json")))
    def test_read_cli(self):
        out=io.StringIO()
        with redirect_stdout(out):self.assertEqual(i.main(["read",str(P/"example.json")]),0)
        self.assertEqual(json.loads(out.getvalue()),json.loads(read("readout.json")))
    def test_rank_alternatives_different(self):
        q=i.readout(self.q,self.w)
        for s in q["samples"]:
            labels=[s["suggestion"]]+s["alternatives"]
            self.assertEqual(len(set(labels)),3)
            self.assertTrue(all(x in i.ALPHABET for x in labels))
            self.assertGreaterEqual(s["relative_gap"],0)
    def test_scale_translation(self):
        src=self.q["samples"][0]["strokes"]
        alt=[[[2*x+100,2*y-55] for x,y in s] for s in src]
        self.assertEqual(i.points(src),i.points(alt))
    def test_no_path(self):
        src=self.q["samples"][0]["strokes"]
        x=src[0][0]
        with self.assertRaisesRegex(ValueError,"extent"):i.points([[x,x]])
    def test_nonfinite(self):
        x=copy.deepcopy(self.q["samples"][0]["strokes"]);x[0][0][0]=float("nan")
        with self.assertRaisesRegex(ValueError,"coordinate"):i.points(x)
    def test_id_duplicate(self):
        y=self.q["samples"][0];a={"samples":[y,y]}
        with self.assertRaisesRegex(ValueError,"repeated"):i.readout(a,self.w)
    def test_no_extra_sample_fields(self):
        a=copy.deepcopy(self.q);a["samples"][0]["label"]="x"
        with self.assertRaisesRegex(ValueError,"id and strokes"):i.readout(a,self.w)
    def test_model_format(self):
        self.w["prototypes"]["a"][0][0]=-1
        with self.assertRaisesRegex(ValueError,"prototypes"):i.validate(self.w)
    def test_frozen_writer_split(self):
        q=json.loads(read("evaluation.json"))
        self.assertEqual((q["fit_writer_count"],q["development_writer_count"],q["holdout_writer_count"]),(32,8,20))
        self.assertEqual(q["holdout"]["model"]["rows"],q["holdout"]["occupancy_centroid"]["rows"])
        self.assertEqual(q["holdout"]["model"]["rows"],1040-q["holdout_feature_repeats_excluded"])
    def test_canonical_bytes(self):
        for n in ("weights","evaluation"):
            x=read(n+".json");self.assertEqual(x,i.j(json.loads(x)))
