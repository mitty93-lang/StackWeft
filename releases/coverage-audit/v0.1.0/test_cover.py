"""Tests use the two published snapshots, never generated market records."""
import json
from pathlib import Path
import subprocess
import sys
import unittest
from coverage_audit import audit

ROOT = Path(__file__).resolve().parent
OLD = ROOT / "snapshots/catalogue-v0.1.0.json"
NEW = ROOT / "snapshots/catalogue-v0.1.1.json"


class Coverage(unittest.TestCase):
    def test_totals(self):
        cur = audit(NEW)["current"]
        self.assertEqual([cur[k] for k in ("categories", "offerings", "mapped_categories", "domains", "mapped_domains")],
                         [181, 24, 21, 30, 13])

    def test_delta(self):
        self.assertEqual(audit(NEW, OLD)["delta"],
                         dict(categories=1, offerings=16, mapped_categories=11, domains=0, mapped_domains=5))

    def test_domain_totals(self):
        cur = audit(NEW)["current"]
        self.assertEqual(sum(len(row["gaps"]) for row in cur["by_domain"]), 160)
        self.assertEqual(sum(row["mapped"] for row in cur["by_domain"]), 21)

    def test_change_ids(self):
        self.assertEqual(audit(NEW, OLD)["changes"]["added_categories"], ["SW-09-07"])
        self.assertEqual(len(audit(NEW, OLD)["changes"]["added_offerings"]), 16)

    def test_symmetric_changes(self):
        result = audit(OLD, NEW)["changes"]
        self.assertEqual(result["removed_categories"], ["SW-09-07"])
        self.assertEqual(len(result["removed_offerings"]), 16)
        self.assertEqual(result["added_offerings"], [])

    def test_cli_verified_report(self):
        args = [sys.executable, str(ROOT / "coverage_audit.py"), str(NEW), "--baseline", str(OLD)]
        result = subprocess.run(args, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(result.stdout), audit(NEW, OLD))

    def test_invalid_id_from_real_snapshot(self):
        from coverage_audit import validate
        draft = json.loads(NEW.read_bytes())
        draft["offerings"].append(draft["offerings"][0])
        with self.assertRaisesRegex(ValueError, "duplicate ID"):
            validate(draft)

    def test_dangling_references_from_real_snapshot(self):
        from coverage_audit import validate
        draft = json.loads(NEW.read_bytes())
        referred = draft["offerings"][0]["category_ids"][0]
        draft["categories"] = [r for r in draft["categories"] if r["id"] != referred]
        with self.assertRaisesRegex(ValueError, "invalid category references"):
            validate(draft)

    def test_offer_scope_is_not_market_share(self):
        c = audit(NEW)["current"]
        self.assertEqual(c["domains"] - c["mapped_domains"], 17)
        self.assertNotIn("market_share", c)
