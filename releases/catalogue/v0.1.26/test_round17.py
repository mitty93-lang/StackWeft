from pathlib import Path
import json, subprocess, sys, unittest
from stackweft import validate


class Round17(unittest.TestCase):
    def test_real_catalogue_validation(self):
        d=validate(json.loads(Path("catalogue-v0.1.26.json").read_text()))
        rows=json.loads(Path("cross-domain-round17.json").read_text())
        cats={x["id"]:x for x in d["categories"]}
        self.assertEqual(len(cats),181)
        self.assertEqual(len(d["offerings"]),586)
        self.assertEqual(d["offerings"][-30:],rows)
        self.assertEqual([o["id"] for o in rows],[f"SWO-{i:04}" for i in range(557,587)])
        self.assertEqual(len({cats[o["category_ids"][0]]["domain"] for o in rows}),30)
        self.assertEqual({cats[o["category_ids"][0]]["type"] for o in rows},
                         {"product","resource","tool","service"})

    def test_catalogue_entry_point(self):
        cmd=[sys.executable,"stackweft.py","--category","SW-10-02","--offerings","--format","json"]
        out=subprocess.check_output(cmd,text=True)
        json.loads(out)
        self.assertIn("LangSmith Prompt Management",out)
        self.assertIn("Prompt Flow variants and versioned flows",out)
