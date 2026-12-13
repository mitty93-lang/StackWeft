# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
import json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parent
class RoundTests(unittest.TestCase):
    def test_exact_record_ids_and_prior_uniqueness(self):
        data=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())
        rows=json.loads((ROOT/"cross-domain-round16.json").read_text())
        self.assertEqual(data["offerings"][-30:],rows)
        self.assertEqual([r["id"] for r in rows],[f"SWO-{n:04}" for n in range(527,557)])
        self.assertEqual(len(set(r["source_url"].lower().rstrip("/") for r in data["offerings"])),556)
    def test_category_breadth(self):
        data=json.loads((ROOT/"catalogue-v0.1.25.json").read_text())
        lookup={c["id"]:c for c in data["categories"]}
        rows=data["offerings"][-30:]
        cats=[lookup[r["category_ids"][0]] for r in rows]
        self.assertEqual(len({c["domain"] for c in cats}),30)
        self.assertEqual({c["type"] for c in cats},{"product","tool","service","resource"})
