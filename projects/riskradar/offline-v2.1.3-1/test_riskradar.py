import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import riskradar

ROOT = Path(__file__).parent

class RiskRadarTests(unittest.TestCase):
    def test_example(self):
        report = riskradar.summarize(riskradar.load_findings(ROOT / "example.json"))
        self.assertEqual(report["total"], 2)
        self.assertEqual(report["unresolved"], 1)
        self.assertEqual(report["risk_points"], 2)
        self.assertEqual(report["by_status"]["resolved"], 1)

    def test_invalid_and_duplicate(self):
        row = {"id": "x", "title": "Finding", "severity": "high", "status": "open"}
        with self.assertRaises(ValueError):
            riskradar.normalize([row, row])
        with self.assertRaises(ValueError):
            riskradar.normalize([dict(row, severity="invalid")])

    def test_csv_and_sort(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input.csv"
            path.write_text("id,title,severity,status\na,A,low,open\nb,B,high,open\n", encoding="utf-8")
            rows = riskradar.load_findings(path)
            self.assertEqual([x["id"] for x in rows], ["b", "a"])

    def test_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            cmd = [sys.executable, str(ROOT / "riskradar.py"), str(ROOT / "example.json"),
                   "--format", "json", "--output", str(path)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 0)
            self.assertEqual(json.loads(path.read_text())["total"], 2)
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 2)

    def test_empty_register(self):
        report = riskradar.summarize([])
        self.assertEqual(report["risk_points"], 0)
        self.assertIn("Total findings: 0", riskradar.markdown(report))

if __name__ == "__main__":
    unittest.main()
