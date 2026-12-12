import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from lab import run
ROOT=Path(__file__).parent
class Tests(unittest.TestCase):
    def test_train_eval(self):
        with tempfile.TemporaryDirectory() as d:
            target=Path(d,"result")
            r=run(ROOT/"train.jsonl",ROOT/"eval.jsonl",target,1.0)
            self.assertEqual(r["train_examples"],18)
            self.assertEqual(r["eval_examples"],9)
            self.assertGreater(r["accuracy"],r["majority_baseline_accuracy"])
            self.assertEqual(json.loads((target/"weights.json").read_text())["schema"],"stackweft.multinomial-nb.v1")
    def test_deterministic_weights(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d,"a"),Path(d,"b")
            for p in (a,b):run(ROOT/"train.jsonl",ROOT/"eval.jsonl",p,1.0)
            self.assertEqual((a/"weights.json").read_bytes(),(b/"weights.json").read_bytes())
    def test_reject_overlap(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(ValueError,"share examples"):run(ROOT/"train.jsonl",ROOT/"train.jsonl",Path(d,"out"),1.0)
    def test_invalid_alpha(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError):run(ROOT/"train.jsonl",ROOT/"eval.jsonl",Path(d,"out"),0.0)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(FileExistsError):run(ROOT/"train.jsonl",ROOT/"eval.jsonl",Path(d),1.0)
    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.run([sys.executable,str(ROOT/"lab.py"),str(ROOT/"train.jsonl"),str(ROOT/"eval.jsonl"),str(Path(d,"test"))],text=True,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr)
