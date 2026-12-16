import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from demo_workflow import cmd, native

ROOT = Path(__file__).parent
DEMO = ROOT / "demo"


class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.work = Path(self.directory.name)
        self.db = self.work / "workspace.sqlite"
        self.pins = json.loads((DEMO / "pins.json").read_text())
        self.jobs = {}
        cmd(self.db, "init")
        for model in ("weightvault", "sparseloom"):
            cmd(self.db, "register", model, "published", self.package(model),
                "--pin", self.pins[f"{model}-published"])
            cmd(self.db, "promote", model, "published")
            for i, source in enumerate(sorted(DEMO.glob(f"{model}-batch*.json"))):
                name = f"{model}-{i}"
                cmd(self.db, "submit", name, model, source)
                self.jobs[name] = (model, source)

    def package(self, model):
        return DEMO / "models" / f"{model}-published"

    def cycle(self, jobs, rows, per_job, *, fail=False):
        p = subprocess.run(
            [sys.executable, "-B", str(ROOT / "servebudget.py"), str(self.db),
             "--jobs", str(jobs), "--rows", str(rows), "--per-job", str(per_job)],
            capture_output=True, timeout=30,
        )
        self.assertEqual(2 if fail else 0, p.returncode, p.stderr.decode())
        if fail:
            return p.stderr.decode()
        return json.loads(p.stdout)

    def test_budget_hold_and_restart_native_parity(self):
        first = self.cycle(2, 500, 500)
        self.assertEqual(237, first["processed_rows"])
        self.assertEqual(["sparseloom-0"], [a["job"] for a in first["processed"]])
        self.assertEqual(4, len(first["held"]))
        self.assertTrue(all(a["reason"] == "per-job-limit" for a in first["held"]))
        next_pass = self.cycle(4, 4000, 1000)
        self.assertEqual(3976, next_pass["processed_rows"])
        self.assertEqual([], next_pass["held"])
        self.assertEqual({"held": [], "processed": [], "processed_rows": 0},
                         self.cycle(20, 20_000, 1000))
        for entry in first["processed"] + next_pass["processed"]:
            model, source = self.jobs[entry["job"]]
            recorded = cmd(self.db, "result", entry["job"])
            self.assertEqual(native(model, self.package(model), source, self.work),
                             recorded["result"])
            self.assertEqual(entry, recorded["receipt"])

    def test_interleaves_models_before_second_large_job(self):
        report = self.cycle(2, 2000, 1000)
        self.assertEqual(["weightvault-0", "sparseloom-0"],
                         [a["job"] for a in report["processed"]])
        self.assertEqual(3, len(report["held"]))
        self.assertTrue(all(a["reason"] == "pass-budget" for a in report["held"]))

    def test_invalid_budget_does_not_run_queued_jobs(self):
        self.assertIn("invalid pass budget", self.cycle(0, 4000, 1000, fail=True))
        for ident in self.jobs:
            self.assertEqual("queued", cmd(self.db, "status", ident)["status"])
