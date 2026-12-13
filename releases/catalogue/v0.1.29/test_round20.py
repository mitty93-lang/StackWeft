import json,subprocess,sys,unittest
from pathlib import Path
from stackweft import validate
P=Path(__file__).resolve().parent

class CatalogueEvidence(unittest.TestCase):
    def test_exact_addition(self):
        d=validate(json.loads((P/"catalogue-v0.1.29.json").read_text()))
        n=json.loads((P/"cross-domain-round20.json").read_text())
        by={r["id"]:r for r in d["categories"]}
        self.assertEqual(d["offerings"][-30:],n)
        self.assertEqual(len(d["offerings"]),676)
        self.assertEqual(len({x["source_url"].casefold().rstrip("/") for x in d["offerings"]}),676)
        self.assertEqual([x["id"] for x in n],[f"SWO-{i:04d}" for i in range(647,677)])
        self.assertEqual(len({by[x["category_ids"][0]]["domain"] for x in n}),30)
        self.assertEqual({by[x["category_ids"][0]]["type"] for x in n},{"product","resource","tool","service"})

    def test_actual_query_cli(self):
        cmd=[sys.executable,str(P/"stackweft.py"),"--category","SW-12-03","--offerings","--format","json"]
        out=subprocess.check_output(cmd,text=True)
        self.assertIn("OpenCost",out)
        json.loads(out)

    def test_coverage_ledger(self):
        d=json.loads((P/"catalogue-v0.1.29.json").read_text())
        cov=json.loads((P/"implementation-coverage.json").read_text())
        added=set(cov["qualified_increment_evidence"])
        remaining=set(cov["without_verified_first_party_increment"])
        self.assertIn("SW-12-03",added)
        self.assertFalse(added & remaining)
        self.assertEqual(added|remaining,{c["id"] for c in d["categories"]})
        self.assertEqual(cov["complete_taxonomy_ids"],[])
