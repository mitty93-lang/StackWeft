import json,subprocess,sys,unittest
from pathlib import Path
from stackweft import select,validate
from init_catalogue import generate
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def setUp(self):self.d=validate(json.loads((ROOT/"catalogue-v0.1.1.json").read_text()))
    def test_data_reproduction(self):
        self.assertEqual(self.d,generate((ROOT/"seed.txt").read_text(),json.loads((ROOT/"offerings_seed.json").read_text())))
    def test_observed_inventory(self):
        self.assertEqual((len({x["domain"] for x in self.d["categories"]}),len(self.d["categories"]),len(self.d["offerings"])),(30,181,24))
        self.assertEqual(len({x["source_url"] for x in self.d["offerings"]}),24)
    def test_retained_initial_offer(self):
        self.assertEqual(self.d["offerings"][0]["id"],"SWO-0001")
        self.assertEqual(self.d["offerings"][0]["provider"],"NVIDIA")
    def test_model_serving_category(self):
        self.assertEqual(select(self.d,"model-serving")[0]["id"],"SW-09-07")
    def test_offering_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--search","monai","--format","json"],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout)[0]["source_url"],"https://github.com/Project-MONAI/MONAI")
    def test_domain_cli(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","inference","--format","csv"],capture_output=True,text=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn("ONNX Runtime",r.stdout)
