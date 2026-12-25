import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from decimal import Decimal as D,localcontext
from fractions import Fraction as F
from pathlib import Path
from unittest import TestCase,mock
from luminancecards import card,evaluate,bundle,sha
class CardTests(TestCase):
    def test_exact_fragment(self):
        p=Path("upstream/color_arithmetic.py").read_bytes();t=ast.parse(p.decode())
        self.assertEqual(sha(p),"c8c52fa9ff3620ffaf330e656370e3a519bbe89af36519267162ba7b31d172c0")
        self.assertEqual([type(x).__name__ for x in t.body],["Import","FunctionDef","FunctionDef"])
        self.assertEqual({x.name:sha(ast.get_source_segment(p.decode(),x).encode()) for x in t.body if isinstance(x,ast.FunctionDef)},{"rgb":"0f7246f94a1ad7a012c8d2fc43a95dd9587b2188fc72bdb3e4d1def323b119fc","luminance":"85a0c783e0d8c908fef169867996e9b15f7886f2e37b8d25cd4724ff1f0c56f0"})
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","color_arithmetic.py"})
    def test_decimal_oracle(self):
        count=0
        with localcontext() as c:
            c.prec=50
            for channels in product((0,1,10,11,64,128,200,255),repeat=3):
                h="#"+"".join(f"{x:02X}" for x in channels);d=card(h)
                def f(x):
                    x=D(x)/255
                    return x/D("12.92") if x<=D(".04045") else ((x+D(".055"))/D("1.055"))**D("2.4")
                expected=sum(f(x)*w for x,w in zip(channels,map(D,(".2126",".7152",".0722"))))
                self.assertLessEqual(abs(D(d["luminance_12dp"])-expected),D("0.000000000000501"))
                self.assertEqual(F(d["channel_mean"]),F(sum(channels),3));self.assertEqual(d["rgb"],list(channels));count+=1
        self.assertEqual(count,512)
    def test_example_and_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual([(x["channel_mean_relation"],x["luminance_12dp_relation"])for x in r["pairs"]],[("equal","less"),("equal","less"),("equal","equal"),("less","less")])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"0.212600000000",z.read("worksheet.txt"));self.assertIn(b"0.212600000000",z.read("answer-key.txt"))
    def test_invalid(self):
        for v in ("#abc","#abcd12x","00ff00","#ABCDEF00","<color>",True,None):
            with self.assertRaises(ValueError):card(v)
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","luminancecards.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("luminancecards.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
