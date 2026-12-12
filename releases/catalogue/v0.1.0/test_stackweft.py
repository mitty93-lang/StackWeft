import copy,json,subprocess,sys,unittest
from pathlib import Path
from stackweft import validate,select
from init_catalogue import generate
R=Path(__file__).parent
class Tests(unittest.TestCase):
    def setUp(self):self.d=validate(json.loads((R/"catalogue-v0.1.0.json").read_text()))
    def test_reproducible_catalogue(self):self.assertEqual(self.d,generate((R/"seed.txt").read_text(),json.loads((R/"offerings_seed.json").read_text())))
    def test_expected_breadth(self):
        self.assertEqual(len({r["domain"] for r in self.d["categories"]}),30)
        self.assertEqual(len(self.d["categories"]),180)
        self.assertEqual(len(self.d["offerings"]),8)
    def test_filter(self):
        r=select(self.d,"search","knowledge","product");self.assertEqual(len(r),1)
        self.assertEqual(r[0]["name"],"Enterprise search")
    def test_duplicate_category(self):
        self.d["categories"].append(copy.deepcopy(self.d["categories"][0]))
        with self.assertRaises(ValueError):validate(self.d)
    def test_missing_reference(self):
        self.d["categories"][0]["domain_references"]=["missing"]
        with self.assertRaises(ValueError):validate(self.d)
    def test_offerings_cli(self):
        r=subprocess.run([sys.executable,str(R/"stackweft.py"),"--offerings","--search","copilot","--format","json"],text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout)[0]["provider"],"GitHub")
    def test_cli(self):
        r=subprocess.run([sys.executable,str(R/"stackweft.py"),"--format","csv","--search","accelerators"],text=True,capture_output=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(r.stdout.splitlines()),3)
