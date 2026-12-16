from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from demo_workflow import cmd, native

HERE = Path(__file__).parent
DEMO = HERE / "demo"


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.db = self.dir / "source.sqlite"
        self.snap = self.dir / "backup.sqlite"
        self.dst = self.dir / "restored.sqlite"
        cmd(self.db, "init")

    def run_tool(self, op, src, out, *a, error=None):
        p = subprocess.run([sys.executable, "-B", str(HERE / "serverecovery.py"), op,
                            str(src), str(out), *a], capture_output=True, timeout=15)
        self.assertEqual(0 if error is None else 2, p.returncode, p.stderr.decode())
        if error is not None:
            self.assertIn(error, p.stderr.decode())
            self.assertEqual(b"", p.stdout)
            return
        return json.loads(p.stdout)

    def test_real_workspace_can_resume(self):
        pins = json.loads((DEMO / "pins.json").read_text())
        for model in ("sparseloom", "weightvault"):
            cmd(self.db, "register", model, "published", DEMO / "models" / f"{model}-published",
                "--pin", pins[f"{model}-published"])
            cmd(self.db, "promote", model, "published")
        first = DEMO / "sparseloom-batch.json"
        second = DEMO / "weightvault-batch-1.json"
        cmd(self.db, "submit", "complete", "sparseloom", first)
        prior = cmd(self.db, "run", "complete")
        cmd(self.db, "submit", "queued", "weightvault", second)
        receipt = self.run_tool("backup", self.db, self.snap)
        self.assertEqual([2, 2, 1, 1237], [receipt[k] for k in ("models", "jobs", "completed", "rows")])
        self.assertEqual(receipt, self.run_tool("restore", self.snap, self.dst, "--sha256", receipt["sha256"]))
        self.assertEqual(prior, cmd(self.dst, "result", "complete"))
        self.assertEqual("queued", cmd(self.dst, "status", "queued")["status"])
        result = cmd(self.dst, "run", "queued")
        self.assertEqual(1000, result["receipt"]["rows"])
        self.assertEqual(native("weightvault", DEMO / "models/weightvault-published", second, self.dir), result["result"])
        self.assertEqual("queued", cmd(self.db, "status", "queued")["status"])

    def test_modified_snapshot_and_existing_destination(self):
        receipt = self.run_tool("backup", self.db, self.snap)
        self.snap.write_bytes(self.snap.read_bytes() + b"x")
        self.run_tool("restore", self.snap, self.dst, "--sha256", receipt["sha256"], error="trusted SHA-256")
        self.assertFalse(self.dst.exists())
        self.dst.write_bytes(b"unchanged")
        self.run_tool("restore", self.snap, self.dst, "--sha256", receipt["sha256"], error="already exists")
        self.assertEqual(b"unchanged", self.dst.read_bytes())

    def test_matching_hash_does_not_admit_unknown_schema(self):
        self.run_tool("backup", self.db, self.snap)
        c = sqlite3.connect(self.snap)
        c.execute("CREATE TABLE unexpected (value INTEGER)")
        c.close()
        pin = sha256(self.snap.read_bytes()).hexdigest()
        self.run_tool("restore", self.snap, self.dst, "--sha256", pin, error="schema differs")
        self.assertFalse(self.dst.exists())

    def test_explicitly_holds_active_wal(self):
        c = sqlite3.connect(self.db)
        try:
            self.assertEqual("wal", c.execute("PRAGMA journal_mode=WAL").fetchone()[0])
            c.execute("INSERT INTO event(verb,name,version) VALUES ('test','fixture','v1')")
            c.commit()
            self.assertTrue((self.dir / "source.sqlite-wal").stat().st_size > 0)
            self.run_tool("backup", self.db, self.snap, error="WAL-mode")
            self.assertFalse(self.snap.exists())
            self.assertEqual(1, c.execute("SELECT count(*) FROM event").fetchone()[0])
        finally:
            c.close()
