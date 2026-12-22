"""Exercise the public CLI with exact LocalBatch receipts on licensed real inputs."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent
FIXTURES = ROOT / "fixtures"
PINS = {
    "sparseloom": "760ec063af251cf259f64977e44bc5b9fc8e2ce93c9b6bc7611cebed6dfabf43",
    "weightvault": "6da18346f2958e6a4a271b4872e3c737174cb9cdeaba03ad6c9404f9091866fc",
}


class PortableReceipt(unittest.TestCase):
    def cli(self, model, **overrides):
        inputs = {
            "job": model + "-live-0",
            "model": model,
            "version": "published",
            "pin": PINS[model],
            **{name: str(FIXTURES / f"{model}-{name}.json")
               for name in ("batch", "manifest", "result")},
        }
        inputs.update(overrides)
        arguments = [value for key, item in inputs.items() for value in ("--" + key, item)]
        return subprocess.run(
            [sys.executable, "-I", str(ROOT / "verify_receipt.py"), *arguments],
            capture_output=True, text=True, timeout=15,
        )

    def test_stock_receipts(self):
        for model in PINS:
            with self.subTest(model=model):
                result = self.cli(model)
                count = len(json.loads((FIXTURES / f"{model}-batch.json").read_text())["rows"])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "receipt_consistent": True, "job": model + "-live-0",
                    "model": model, "version": "published", "rows": count,
                })

    def test_wrong_version_and_pin(self):
        for model, pin in PINS.items():
            for override in ({"version": "comparison"}, {"pin": ("1" if pin[0] == "0" else "0") + pin[1:]}):
                with self.subTest(model=model, override=override):
                    result = self.cli(model, **override)
                    self.assertEqual(result.returncode, 2, result.stdout)
                    self.assertEqual(result.stdout, "")

    def test_altered_real_receipts(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "altered.json"
            for model in PINS:
                original = (FIXTURES / f"{model}-result.json").read_text()
                for key, value in (("rows", True), ("status", "queued")):
                    with self.subTest(model=model, key=key):
                        altered = json.loads(original)
                        altered["receipt"][key] = value
                        path.write_text(json.dumps(altered))
                        result = self.cli(model, result=str(path))
                        self.assertEqual(result.returncode, 2, result.stdout)
                        self.assertEqual(result.stdout, "")
