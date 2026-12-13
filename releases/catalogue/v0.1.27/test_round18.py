import json,subprocess,sys,unittest
from pathlib import Path
from stackweft import validate
P=Path(__file__).resolve().parent


class RoundTests(unittest.TestCase):
    def test_exact_structure(self):
        d=validate(json.loads((P/"catalogue-v0.1.27.json").read_text()))
        fragment=json.loads((P/"cross-domain-round18.json").read_text())
        by={r["id"]:r for r in d["categories"]}
        self.assertEqual(d["offerings"][-30:],fragment)
        self.assertEqual(len(d["offerings"]),616)
        self.assertEqual(len({r["source_url"].lower().rstrip("/") for r in d["offerings"]}),616)
        self.assertEqual([r["id"] for r in fragment],[f"SWO-{i:04}" for i in range(587,617)])
        self.assertEqual(len({by[r["category_ids"][0]]["domain"] for r in fragment}),30)
        self.assertEqual({by[r["category_ids"][0]]["type"] for r in fragment},{"product","service","resource","tool"})

    def test_catalogue_query_cli(self):
        cmd=[sys.executable,str(P/"stackweft.py"),"--category","SW-04-04","--offerings","--format","json"]
        r=subprocess.check_output(cmd,text=True)
        json.loads(r)
        self.assertIn("Dolt version-controlled SQL tables",r)
