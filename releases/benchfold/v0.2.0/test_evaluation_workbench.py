import csv,io,json,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
from evaluation_workbench import compute,bundle,sha
DATA=Path("data/penguins.csv").read_bytes()
REF=Path("verified-run")
class Workbench(unittest.TestCase):
 def test_exact_full_evaluation(self):
    f,e=compute(DATA)
    rows=list(csv.DictReader(io.StringIO(f["heldout.csv"].decode())))
    self.assertEqual(len(rows),119)
    self.assertEqual([sum(r[k]==r["observed"] for r in rows) for k in ("all","bill","size","majority")],[115,107,88,52])
    for k,m in e["models"].items():
        matrix=m["confusion"]
        for y in matrix:
            for p,v in matrix[y].items():self.assertEqual(v,sum(r["observed"]==y and r[k]==p for r in rows))
        self.assertEqual(sum(e["paired_comparison"][k].values()),119)
    self.assertIn(b"115 / 119",f["report.html"])
 def test_replay_and_wrong_source(self):
    a,_=bundle(DATA,REF);b,_=bundle(DATA,REF);self.assertEqual(a,b)
    with self.assertRaises(ValueError):bundle(DATA+b"\n",REF)
    with zipfile.ZipFile(io.BytesIO(a)) as z:self.assertEqual(z.read("weights.json"),(REF/"weights.json").read_bytes())
 def test_cli_end_to_end(self):
    with tempfile.TemporaryDirectory() as td:
        z=Path(td)/"report.zip"
        def call(op,*args):return subprocess.run([sys.executable,"-B","evaluation_workbench.py",op,"data/penguins.csv",str(z),*args],capture_output=True)
        a=call("evaluate");self.assertEqual(a.returncode,0,a.stderr);pin=json.loads(a.stdout)["bundle_sha256"]
        self.assertEqual(call("verify","--sha256",pin).returncode,0)
        old=z.read_bytes();self.assertEqual(call("evaluate").returncode,2);self.assertEqual(z.read_bytes(),old)
        z.write_bytes(old+b"x");self.assertEqual(call("verify","--sha256",sha(z.read_bytes())).returncode,2)
