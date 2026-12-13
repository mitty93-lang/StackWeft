import copy,io,json,unittest
from contextlib import redirect_stdout
from pathlib import Path
import relieftwin as r
P=Path(__file__).parent/"verified-run"
def read(n):return (P/n).read_text(encoding="utf-8")
class ReliefTwinTests(unittest.TestCase):
    def setUp(self):
        self.q=json.loads(read("example.json"));self.w=r.validate(json.loads(read("weights.json")))
    def test_cli_profile(self):
        s=io.StringIO()
        with redirect_stdout(s):self.assertEqual(r.main(["profile",str(P/"example.json")]),0)
        self.assertEqual(json.loads(s.getvalue()),json.loads(read("profile.json")))
    def test_profile_distances(self):
        p=r.profile(self.q,self.w)["points"]
        self.assertEqual(p[0]["distance_from_first_km"],0)
        self.assertEqual(p[0]["estimated_segment_grade_percent"],None)
        self.assertTrue(all(x["distance_from_first_km"]<=y["distance_from_first_km"] for x,y in zip(p,p[1:])))
    def test_repeated_point_has_no_grade(self):
        x=self.q["points"][0];q=r.profile({"points":[x,x]},self.w)["points"]
        self.assertIsNone(q[1]["estimated_segment_grade_percent"])
        self.assertEqual(q[1]["distance_from_first_km"],0)
    def test_outside_region(self):
        p=r.profile({"points":[[0,0]]},self.w)["points"][0]
        self.assertIsNone(p["estimated_elevation_m"])
        self.assertEqual(p["review"],"no local fitted support")
    def test_invalid_coordinate(self):
        with self.assertRaisesRegex(ValueError,"degrees"):r.profile({"points":[[7,110]]},self.w)
    def test_exact_field_envelope(self):
        with self.assertRaisesRegex(ValueError,"ordered"):r.profile({"points":self.q["points"],"street":"unknown"},self.w)
    def test_model_cell_count_suppression(self):
        k=next(iter(self.w["cells"]));self.w["cells"][k][1]=1
        with self.assertRaisesRegex(ValueError,"invalid trained cell"):r.validate(self.w)
    def test_benchmark_support(self):
        q=json.loads(read("evaluation.json"))
        self.assertGreater(q["holdout_sampled"],q["holdout_supported"])
        self.assertEqual(q["holdout_supported"],q["holdout"]["model"]["rows"])
        self.assertEqual(q["holdout"]["model"]["rows"],q["holdout"]["nearest_cell"]["rows"])
    def test_no_partition_overlap(self):
        tiles=[(i,j) for i in range(170,220) for j in range(1090,1190)]
        groups={k:{p for p in tiles if r.part(p)==k} for k in ("train","development","test")}
        self.assertEqual(sum(map(len,groups.values())),len(tiles))
        self.assertFalse(groups["test"]&groups["train"])
    def test_canonical_json(self):
        for n in ("weights","evaluation"):
            q=read(n+".json");self.assertEqual(q,r.j(json.loads(q)))
