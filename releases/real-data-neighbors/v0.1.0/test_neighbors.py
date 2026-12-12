import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from neighbors import train,predict,fit
from benchmark import load,split
ROOT=Path(__file__).parent
DATA=ROOT/"wine.data"; BASE=ROOT/"baseline-evaluation.json"
class Tests(unittest.TestCase):
    def test_split_receipt_matches(self):
        with tempfile.TemporaryDirectory() as t:
            r=train(DATA,BASE,Path(t,"out"))
            self.assertEqual(r["splits"],json.loads(BASE.read_text())["splits"])
    def test_measures_difference(self):
        with tempfile.TemporaryDirectory() as t:
            r=train(DATA,BASE,Path(t,"out"))
            self.assertEqual(r["difference_in_correct"],r["test"]["correct"]-r["baseline_test_correct"])
            self.assertIn(r["k_selected"],(1,3,5,7))
    def test_real_fixture_inference(self):
        rows,_,_=load(DATA);a,_,b=split(rows,42);m=fit(a)
        self.assertTrue(all(predict(m,x,3) in (1,2,3) for x in b))
    def test_old_weights_repeat(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t,"a"),Path(t,"b");train(DATA,BASE,a);train(DATA,BASE,b)
            self.assertEqual((a/"weights.json").read_bytes(),(b/"weights.json").read_bytes())
    def test_cli_train(self):
        with tempfile.TemporaryDirectory() as t:
            q=subprocess.run([sys.executable,str(ROOT/"neighbors.py"),"train",str(DATA),str(BASE),str(Path(t,"out"))],capture_output=True,text=True)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual(json.loads(q.stdout)["test"]["total"],34)
    def test_cli_predict(self):
        with tempfile.TemporaryDirectory() as t:
            a=Path(t,"out");train(DATA,BASE,a)
            rows,_,_=load(DATA);_,_,test=split(rows,42)
            q=subprocess.run([sys.executable,str(ROOT/"neighbors.py"),"predict",str(a/"weights.json"),*map(str,next(iter(test)))],capture_output=True,text=True)
            self.assertEqual(q.returncode,0,q.stderr);self.assertIn(json.loads(q.stdout)["class"],(1,2,3))
