from decimal import Decimal
import csv,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from regression_gate import gate
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"paired-holdout.csv"

class CanaryChecks(unittest.TestCase):
    def test_actual_result(self):
        actual=gate(DATA,Decimal(0),30)
        self.assertEqual(actual,json.loads((ROOT/"paired-result.json").read_text()))
        self.assertEqual(actual["overall"]["cases"],1968)
        self.assertTrue(actual["passed"])

    def run_variant(self,change):
        with DATA.open() as f:
            rows=list(csv.reader(f))
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"cases.csv"
            with path.open("w",newline="") as f:
                csv.writer(f).writerows(change(rows))
            return subprocess.run([sys.executable,str(ROOT/"regression_gate.py"),str(path)],capture_output=True,text=True)

    def test_reversed_models(self):
        def swap(rows):
            for x in rows[1:]:
                x[3],x[4]=x[4],x[3]
            return rows
        out=self.run_variant(swap)
        self.assertEqual(out.returncode,1,out.stderr)
        self.assertEqual(json.loads(out.stdout)["overall"]["status"],"regression")

    def test_insufficient_rows(self):
        out=self.run_variant(lambda rows:rows[:3])
        self.assertEqual(out.returncode,1)
        self.assertEqual(json.loads(out.stdout)["overall"]["status"],"insufficient")

    def test_duplicate_case(self):
        out=self.run_variant(lambda rows:[*rows[:3],rows[1]])
        self.assertEqual(out.returncode,2)
        self.assertIn("duplicate",out.stderr)

    def test_preserve_order_of_result(self):
        out=self.run_variant(lambda r:r[:1]+list(reversed(r[1:])))
        self.assertEqual(out.returncode,0,out.stderr)
        self.assertEqual(json.loads(out.stdout),json.loads((ROOT/"paired-result.json").read_text()))

    def test_noncompensatory_segment(self):
        def swap_cold(rows):
            for row in rows[1:]:
                if row[1]=="under-15C":
                    row[3],row[4]=row[4],row[3]
            return rows
        out=self.run_variant(swap_cold)
        got=json.loads(out.stdout)
        self.assertEqual(out.returncode,1)
        self.assertEqual(got["overall"]["status"],"pass")
        self.assertEqual(got["segments"]["under-15C"]["status"],"regression")

    def test_nonfinite(self):
        def bad(rows):
            rows[1][3]="NaN"
            return rows
        self.assertEqual(self.run_variant(bad).returncode,2)
