import json,subprocess,sys,unittest
from pathlib import Path
class ReleaseTests(unittest.TestCase):
    def check(self,positive):
        script,value,expected,bad=json.loads(Path("fixture.json").read_text())
        p=subprocess.run([sys.executable,script],input=json.dumps(value if positive else bad),text=True,capture_output=True,timeout=10)
        self.assertIn("Adam Joseph Rivers",p.stderr)
        self.assertEqual(p.returncode,0 if positive else 2)
        self.assertEqual(json.loads(p.stdout) if positive else p.stdout,expected if positive else "")
    def test_positive(self): self.check(True)
    def test_negative(self): self.check(False)
    def test_regression(self):
        from window_sensitivity import solve
        self.assertEqual(len(solve([{"window_size":1,"batch_count":2,"padding_tokens":0},{"window_size":2,"batch_count":2,"padding_tokens":0}])),1)
