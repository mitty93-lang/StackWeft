import json,subprocess,sys,unittest
from pathlib import Path
from inference import predict,read,validate
BASE=Path(__file__).resolve().parent
V=BASE/"verified-run"


class DriveTests(unittest.TestCase):
    def test_full_weights_and_fixture(self):
        w=validate(read(V/"weights.json"))
        self.assertEqual(predict(w,read(V/"example.json")),read(V/"example-result.json"))

    def test_cli_and_invalid_shape(self):
        cmd=[sys.executable,str(BASE/"inference.py")]
        valid=subprocess.run(cmd+[str(V/"example.json")],capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(valid.stdout),read(V/"example-result.json"))
        bad=subprocess.run(cmd+[str(V/"example-result.json")],capture_output=True,text=True)
        self.assertEqual(bad.returncode,2)

    def test_bad_model(self):
        w=read(V/"weights.json")
        for patch in ({"labels":[99]}, {"scale":[0.0]*48},{"coef":[]},{"mean":[float("nan")]*48}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                validate({**w,**patch})

    def test_evaluation_receipt(self):
        e=read(V/"evaluation.json")
        self.assertEqual(e["portable_agreement"],e["splits"]["test"]["rows"])
        self.assertEqual(e["test"]["model"]["correct"],5765)
        self.assertEqual(e["test"]["majority"]["correct"],1000)
        self.assertEqual(e["test"]["model"]["correct"],sum(r[i] for i,r in enumerate(e["test"]["model"]["confusion"])))
        self.assertIn(str(e["selected_C"]),e["validation"])

    def test_tie_break_prefers_lower_label(self):
        w=read(V/"weights.json")
        w["coef"]=[[0.0]*48 for i in range(11)]
        w["intercepts"]=[0.0]*11
        self.assertEqual(predict(validate(w),w["mean"])["condition_id"],1)
