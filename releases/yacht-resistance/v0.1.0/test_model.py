import hashlib,json,math,subprocess,sys,unittest
from pathlib import Path
from data_split import dataset
from inference import KEYS,interp,predict,read,valid

P=Path(__file__).parent/"verified-run"


class ModelTests(unittest.TestCase):
    def test_cli(self):
        self.assertEqual(json.loads(subprocess.check_output([sys.executable,"inference.py",str(P/"example.json")])),read(P/"example-result.json"))

    def test_disjoint_hulls(self):
        groups=[set(g) for g,_ in dataset("yacht_hydrodynamics.data")]
        self.assertEqual([len(g) for g in groups],[12,5,5])
        self.assertEqual(len(set.union(*groups)),sum(map(len,groups)))

    def test_replay_holdout_from_weights(self):
        r=read(P/"evaluation.json")["metrics"]["test"]
        _,a=dataset("yacht_hydrodynamics.data")[2]
        fingerprint=(json.dumps(a,sort_keys=True,separators=(",",":"))+"\n").encode()
        self.assertEqual(hashlib.sha256(fingerprint).hexdigest(),r["sha256"])
        m=valid(read(P/"weights.json"))
        e=[abs(predict(m,dict(zip(KEYS,x[:6])))["resistance_ratio"]-x[6]) for x in a]
        mae=sum(e)/len(e)
        self.assertEqual(round(mae,8),r["model"]["mae"])
        speed=sum(abs(math.expm1(interp(m["knots"],x[5]))-x[6]) for x in a)/len(a)
        self.assertEqual(round(speed,8),r["speed_baseline"]["mae"])

    def test_bad_measurements(self):
        m=valid(read(P/"weights.json"));x=read(P/"example.json")
        for val in (False,float("inf"),-1,100):
            with self.subTest(val=val),self.assertRaises(ValueError):
                predict(m,dict(x,froude=val))

    def test_validation_selection(self):
        e=read(P/"evaluation.json")
        self.assertEqual(e["metrics"]["validation"]["model"]["mae"],min(r["mae"] for r in e["validation_grid"]))
