import json,subprocess,sys,unittest
from pathlib import Path
from stackweft import select,validate
from init_catalogue import generate
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def setUp(self):self.d=validate(json.loads((ROOT/"catalogue-v0.1.3.json").read_text()))
    def test_data_reproduction(self):
        self.assertEqual(self.d,generate((ROOT/"seed.txt").read_text(),json.loads((ROOT/"offerings_seed.json").read_text())+json.loads((ROOT/"retrieval-sources.json").read_text())+json.loads((ROOT/"accessibility-sources.json").read_text())))
    def test_observed_inventory(self):
        self.assertEqual((len({x["domain"] for x in self.d["categories"]}),len(self.d["categories"]),len(self.d["offerings"])),(30,181,35))
        self.assertEqual(len({x["source_url"] for x in self.d["offerings"]}),35)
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
    def test_hybrid_offerings(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--offerings","--category","SW-11-02","--format","json"],capture_output=True,text=True,check=True)
        self.assertEqual({row["name"] for row in json.loads(r.stdout)},{"Qdrant","Elasticsearch"})

    def test_unknown_exact_category(self):
        r=subprocess.run([sys.executable,str(ROOT/"stackweft.py"),"--category","SW-11","--format","json"],capture_output=True,text=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(r.stdout,"")

    def test_retention(self):
        baseline=json.loads((ROOT/"offerings_seed.json").read_text())
        self.assertEqual(self.d["offerings"][:len(baseline)],baseline)

    def test_retrieval_category_provenance(self):
        rows=self.d["offerings"][24:28]
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-11-{i:02d}" for i in range(1,7)})
        for o in rows:
            self.assertEqual(set(o["capability_sources"]),set(o["category_ids"]))

    def test_detect_missing_capability_source(self):
        del self.d["offerings"][24]["capability_sources"]["SW-11-02"]
        with self.assertRaisesRegex(ValueError,"capability citations"):
            validate(self.d)
    def test_accessibility_provenance(self):
        rows=self.d["offerings"][28:]
        self.assertEqual(len(rows),7)
        self.assertEqual({c for o in rows for c in o["capability_sources"]},{f"SW-28-{i:02d}" for i in range(1,7)})

    def test_source_host_and_category_cli(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--domain","accessibility","--source-host","SUPPORT.APPLE.COM","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual({o["name"] for o in json.loads(r.stdout)},{"Apple Live Captions","Voice Control for Mac"})
        specific=subprocess.run([*cmd,"--category","SW-28-01"],capture_output=True,text=True,check=True)
        self.assertEqual([o["name"] for o in json.loads(specific.stdout)],["Apple Live Captions"])

    def test_host_matches_secondary_citation(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host","news.microsoft.com","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertIn("Seeing AI",{o["name"] for o in json.loads(r.stdout)})

    def test_host_argument_rejects_urls_and_wildcards(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host"]
        for arg in ("https://support.apple.com","*.apple.com","support.apple.com:443"):
            with self.subTest(arg=arg):
                r=subprocess.run([*cmd,arg],capture_output=True,text=True)
                self.assertEqual(r.returncode,2)
                self.assertFalse(r.stdout)

    def test_host_does_not_match_suffix(self):
        cmd=[sys.executable,str(ROOT/"stackweft.py"),"--offerings","--source-host","apple.com","--format","json"]
        r=subprocess.run(cmd,capture_output=True,text=True,check=True)
        self.assertEqual(json.loads(r.stdout),[])
