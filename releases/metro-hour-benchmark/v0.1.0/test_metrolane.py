import json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from metrolane import QUALIFIED_ARCHIVE,SPLIT,baseline,verify

ROOT=Path(__file__).parent
def cli(*args):
    return subprocess.run([sys.executable,str(ROOT/"metrolane.py"),*map(str,args)],
                          cwd=ROOT,text=True,capture_output=True,timeout=10)

class Tests(unittest.TestCase):
    def test_actual_split_and_duplicates(self):
        counts=cli("verify")
        self.assertEqual(counts.returncode,0)
        self.assertEqual(json.loads(counts.stdout),{"train":1343,"validation":335,"test":336})
        x=json.loads((ROOT/"data/split-manifest.json").read_text())
        self.assertEqual(x["source_sha256"],QUALIFIED_ARCHIVE)
        self.assertEqual([x['splits'][k]['repeated_source_rows_collapsed'] for k in SPLIT],[264,90,91])

    def test_real_chronology(self):
        rows=verify(ROOT/"data")
        self.assertLess(rows['train'][-1][0],rows['validation'][0][0])
        self.assertLess(rows['validation'][-1][0],rows['test'][0][0])
        self.assertEqual(len({t for a in rows.values() for t,_ in a}),2014)

    def test_baseline_exact_cli(self):
        a=cli("baseline")
        self.assertEqual(a.returncode,0)
        self.assertEqual(a.stdout,(ROOT/"BASELINE.json").read_text())
        self.assertAlmostEqual(json.loads(a.stdout)["metrics"]["test"]["hour_of_week_mae_vehicles"],189.01190476190476)

    def test_baseline_coefficients_depend_only_on_train(self):
        r=verify(ROOT/"data"); result=baseline(r)
        if isinstance(r['test'],list):
            # Change held-out row coverage only, leaving all observed records intact.
            r['test']=r['test'][1:];r['validation']=r['validation'][1:]
        shifted=baseline(r)
        self.assertEqual(result['train_clock_bins'],shifted['train_clock_bins'])
        self.assertEqual(result['train_global_median'],shifted['train_global_median'])
        self.assertNotEqual(result['metrics'],shifted['metrics'])

    def test_detect_omitted_real_record(self):
        with tempfile.TemporaryDirectory() as td:
            copy=Path(td)/"data";shutil.copytree(ROOT/"data",copy)
            p=copy/"test.csv";p.write_bytes(b"\n".join(p.read_bytes().splitlines()[:-1])+b"\n")
            result=cli("verify","--data",copy)
            self.assertEqual((result.returncode,result.stdout),(2,""))
            self.assertIn("checksum",result.stderr)

    def test_detect_changed_manifest(self):
        with tempfile.TemporaryDirectory() as td:
            copy=Path(td)/"data";shutil.copytree(ROOT/"data",copy)
            p=copy/"split-manifest.json";m=json.loads(p.read_text());m['splits']['test']['rows']-=1
            p.write_text(json.dumps(m))
            self.assertEqual(cli("verify","--data",copy).returncode,2)

    def test_refuse_wrong_upstream_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            dest=Path(td)/"not-written"
            r=cli("rebuild",ROOT/"data/train.csv",dest)
            self.assertEqual((r.returncode,r.stdout),(2,""));self.assertFalse(dest.exists())
