import json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from fractions import Fraction as F
from pathlib import Path
from unittest import TestCase,mock
from distanceband import evaluate,bundle,sha
class BandTests(TestCase):
    def test_exact_fragment(self):
        p=Path("upstream/distance-fragment.txt").read_bytes()
        self.assertEqual(sha(p),"3d648bcf11b35e2ec20f93f3d93598e91dfab4413237580625cec33e74a153b2")
        self.assertIn(p,Path("distanceband.py").read_bytes())
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","distance-fragment.txt"})
    def test_independent_scaled_integer_oracle(self):
        count=0
        for a,t,p in product(range(-8,9),range(9),range(-8,9)):
            o={"schema":"stackweft.distanceband.lesson.v1","title":"Invented","cards":[{"id":"x","center":str(F(a,8)),"radius":str(F(t,8)),"probe":str(F(p,8))}]}
            row=evaluate(json.dumps(o).encode())["cards"][0]
            lower,upper=a-t,a+t;cls="boundary"if p in (lower,upper)else "inside"if lower<p<upper else "outside"
            self.assertEqual(F(row["lower"]),F(lower,8));self.assertEqual(F(row["upper"]),F(upper,8))
            self.assertEqual(F(row["signed_displacement"]),F(p-a,8));self.assertEqual(F(row["distance"]),F(max(p-a,a-p),8))
            self.assertEqual(row["classification"],cls);self.assertEqual(row["inclusive"],lower<=p<=upper);count+=1
        self.assertEqual(count,2601)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual([x["classification"]for x in r["cards"]],["inside","boundary","outside","boundary"])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"signed_displacement",z.read("worksheet.txt"));self.assertIn(b"signed_displacement",z.read("answer-key.txt"))
    def test_invalid(self):
        x=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in ("1/3","1/0",-1,9,True,None,1.5):
            x["cards"][0]["radius"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(x).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","distanceband.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("distanceband.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
