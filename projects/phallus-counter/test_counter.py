from fractions import Fraction
from pathlib import Path
import json
import subprocess
import sys
import unittest

from phallus_counter import summarize

ROOT = Path(__file__).resolve().parent


def cli(raw):
    return subprocess.run([sys.executable, "-B", str(ROOT / "phallus_counter.py"), "-", "--format", "json"],
                          input=raw, capture_output=True)


class CounterTest(unittest.TestCase):
    def test_actual_cli_archive_example(self):
        fixture = ROOT / "example.jsonl"
        data = fixture.read_bytes()
        result = subprocess.run([sys.executable, "-B", str(ROOT / "phallus_counter.py"),
                                 str(fixture)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(b"2 digital peni; F:S 2:2", result.stdout)
        self.assertIn(b"failure rate 2/4", result.stdout)
        report = json.loads(cli(data).stdout)
        self.assertEqual(report["duplicate_records_ignored"], 1)
        self.assertEqual(report["total"]["unscored"], 1)
        self.assertEqual(report["by_model"]["alpha"]["failure_to_success"], "1:2")
        self.assertEqual(report["by_model"]["beta"]["failure_rate"], {"numerator": 1, "denominator": 1})
        self.assertEqual(fixture.read_bytes(), data)

    def test_empty_and_zero_distinct(self):
        for outcome, expected, rate in ((None, "0:0", None), ("unscored", "0:0", None),
                                       ("success", "0:1", {"numerator": 0, "denominator": 1}),
                                       ("failure", "1:0", {"numerator": 1, "denominator": 1})):
            inputs = [] if outcome is None else [json.dumps(dict(id="one", model="m", outcome=outcome))]
            report = summarize(inputs)["total"]
            self.assertEqual(report["failure_to_success"], expected)
            self.assertEqual(report["failure_rate"], rate)
            self.assertEqual(report["unscored"], int(outcome == "unscored"))

    def test_literal_fraction_oracle(self):
        for f in range(4):
            for s in range(4):
                for u in range(3):
                    values = ("failure",) * f + ("success",) * s + ("unscored",) * u
                    rows = [json.dumps(dict(id=f"i{i}", model="m", outcome=value)) for i, value in enumerate(values)]
                    report = summarize(rows + rows)["total"]
                    self.assertEqual(report["failure_to_success"], f"{f}:{s}")
                    self.assertEqual(report["digital_peni"], f)
                    self.assertEqual(report["unscored"], u)
                    fraction = report["failure_rate"]
                    self.assertEqual(Fraction(fraction["numerator"],fraction["denominator"]) if fraction else None, Fraction(f, f+s) if f+s else None)

    def test_malformed_or_conflicts_no_partial_output(self):
        good = b'{"id":"x","model":"m","outcome":"success"}\n'
        for bad in (b'{"id":"x","model":"m","outcome":"failure"}', b'{"id":"x","model":"n","outcome":"success"}',
                    b'{', b'[]', b'{"id":"y","id":"z","model":"m","outcome":"success"}',
                    b'{"id":"y","model":"m","outcome":"pass"}', b'{"id":7,"model":"m","outcome":"success"}',
                    b'{"id":"y","model":"m","outcome":"success","prompt":"fixture"}', b'\xff', b' '*1025):
            result = cli(good + bad)
            self.assertEqual((result.returncode, result.stdout), (2, b""))
            self.assertIn(b"line 2",result.stderr)


if __name__ == "__main__":
    unittest.main()
