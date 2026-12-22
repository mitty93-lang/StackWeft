"""Run the distributed native replay checks via stock unittest discovery."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parent


class NativeReplayReleaseTests(unittest.TestCase):
    def run_entry(self, filename, timeout):
        result = subprocess.run(
            [sys.executable, "-B", str(ROOT / "replay" / filename)],
            cwd=ROOT, text=True, capture_output=True, timeout=timeout,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.splitlines()

    def test_original_pinned_comparison_and_rollback_jobs(self):
        lines = self.run_entry("verify_integration.py", 34)
        self.assertEqual(len(lines), 7)
        rows = [json.loads(line) for line in lines[:-1]]
        expected = {
            (f"{model}-{mode}", model, version, count)
            for model, count in (("sparseloom", 237), ("weightvault", 1000))
            for mode, version in (
                ("pinned-before-switch", "published"),
                ("comparison-job", "comparison"),
                ("rollback-job", "published"),
            )
        }
        actual = {(r["job"], r["model"], r["version"], r["rows"]) for r in rows}
        self.assertEqual(actual, expected)
        self.assertTrue(all(r["receipt_consistent"] is True and
                            r["native_replay_matches"] is True for r in rows))
        self.assertEqual(json.loads(lines[-1]), {
            "rows_over_replayed_versions": 3711,
            "stock_receipts": 6,
            "wrong_pin_rejections": 6,
        })

    def test_consistent_receipts_with_disagreeing_native_outputs(self):
        self.assertEqual(self.run_entry("verify_discrepancy.py", 20), [
            f"{model} valid receipt with disagreeing scorer returned exit 1"
            for model in ("sparseloom", "weightvault")
        ])
