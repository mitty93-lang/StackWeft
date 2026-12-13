"""Independent real feature and complete weight replay."""
import json,subprocess,sys,unittest
from pathlib import Path
import inference as i
HERE=Path(__file__).resolve().parent
RUN=HERE/"verified-run"

class LetterForm(unittest.TestCase):
    def test_examples(self):
        w=i.weights(i.read(RUN/"weights.json",2_000_000))
        r=json.loads((RUN/"holdout-examples.json").read_text())
        self.assertEqual(len(r),26)
        for row in r:self.assertEqual(i.predict(w,row["input"]),row["prediction"])
    def test_bad_values(self):
        for row in ([],[True]*617,[float("inf")]*617,[1.1]*617):
            with self.assertRaises(ValueError):i.vector(row)
    def test_bad_dimensions(self):
        with self.assertRaises(ValueError):i.weights({"rows":[]})
    def test_model_and_baseline_accuracy(self):
        r=json.loads((RUN/"evaluation.json").read_text())
        self.assertEqual((r["held_out"],r["model"]["correct"],r["centroid_baseline"]["correct"]),(1559,1493,1359))
        self.assertGreater(r["model"]["macro_f1"],r["centroid_baseline"]["macro_f1"])
    def test_cli(self):
        p=subprocess.run([sys.executable,str(HERE/"inference.py"),str(RUN/"example.json")],capture_output=True,check=True)
        self.assertEqual(json.loads(p.stdout),json.loads((RUN/"example-result.json").read_text()))
