import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from benchmark import load,split,fit,predict,evaluate,DIGEST
ROOT=Path(__file__).parent
DATA=ROOT/"wine.data"
class Tests(unittest.TestCase):
    def test_pinned_real_data(self):
        rows,digest,n=load(DATA);self.assertEqual(digest,DIGEST);self.assertEqual(len(rows)+n,178)
    def test_disjoint_frozen_splits(self):
        r,_,_=load(DATA);a,b,c=split(r,42)
        self.assertEqual(len(a)+len(b)+len(c),len(r))
        self.assertEqual(set(a)&set(b)|set(a)&set(c)|set(b)&set(c),set())
        self.assertEqual((a,b,c),tuple(split(r,42)))
    def test_both_use_actual_records(self):
        r,_,_=load(DATA);a,_,c=split(r,42);m=fit(a)
        for algo in ("centroid","gaussian_nb"):
            self.assertTrue(all(predict(m,x,algo) in (1,2,3) for x in c))
    def test_full_benchmark_and_reproducible_weights(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d,"a"),Path(d,"b")
            r=evaluate(DATA,a,42);evaluate(DATA,b,42)
            self.assertEqual((a/"weights.json").read_bytes(),(b/"weights.json").read_bytes())
            self.assertEqual(r["test_selected"]["total"],r["splits"]["test"]["size"])
            self.assertGreater(r["test_selected"]["correct"],r["test_majority"]["correct"])
    def test_predict_entrypoint(self):
        r,_,_=load(DATA);_,_,c=split(r,42);x=next(iter(c))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d,"run");evaluate(DATA,p,42)
            q=subprocess.run([sys.executable,str(ROOT/"benchmark.py"),"predict",str(p/"weights.json"),*map(str,x)],capture_output=True,text=True)
            self.assertEqual(q.returncode,0,q.stderr);self.assertIn(json.loads(q.stdout)["class"],(1,2,3))
    def test_train_entrypoint(self):
        with tempfile.TemporaryDirectory() as d:
            p=subprocess.run([sys.executable,str(ROOT/"benchmark.py"),"train",str(DATA),str(Path(d,"run"))],capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr);self.assertEqual(json.loads(p.stdout)["data_sha256"],DIGEST)
