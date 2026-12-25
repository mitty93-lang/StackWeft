import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from logiccards import expression,evaluate,bundle,sha
class LogicTests(TestCase):
    def test_exact_native_extraction(self):
        selected=Path("classroom_branches.py").read_text()
        self.assertEqual(sha(selected.encode()),"5c70dbe25e2ce1a5302733c9babe28d3b75086081f61339fc4d9952a3d45bb0e")
        t=ast.parse(selected)
        self.assertEqual([type(x).__name__ for x in t.body],["Expr","Import","Assign","Assign","FunctionDef","FunctionDef"])
        self.assertEqual([n.name for n in t.body if isinstance(n,ast.FunctionDef)],["lex","branches"])
        self.assertEqual([str(p) for p in sorted(Path("upstream").iterdir())],["upstream/LICENSE","upstream/NOTICE"])
        keep=lambda s:{(n.name if isinstance(n,ast.FunctionDef) else n.targets[0].id):sha(ast.get_source_segment(s,n).encode()) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name in ("lex","branches") or isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id in ("LIMIT","TOKEN") for t in n.targets)}
        self.assertEqual(keep(selected),{'LIMIT': '6912867291465f6203635de78301221f2b7deb487353fd32d8d1011402c0549a', 'TOKEN': '73c322cb5f99da61bcd790dc25514625c9b82d6a5939a113f5729e7196f137dd', 'lex': '0853370a0f881dea200dd05c10a25ad00e8d8f48615560d296150a0600ba5748', 'branches': '4c7cc14b01693f86fc4549b136756af8a33adeec52655de04a062e674cae5c46'})
    def test_direct_truth_reference(self):
        symbols=["A","B","C","D"];count=0
        for a,b,c in product(symbols,repeat=3):
            cases=[(f"{a} AND ({b} OR {c})",lambda x,y,z:x and (y or z)),(f"{a} OR {b} AND {c}",lambda x,y,z:x or (y and z)),(f"({a} OR {b}) AND {c}",lambda x,y,z:(x or y) and z)]
            for s,oracle in cases:
                bs=expression(s,symbols)
                for flags in product((False,True),repeat=4):
                    d=dict(zip(symbols,flags));actual=any(all(d[k] for k in branch) for branch in bs)
                    self.assertEqual(actual,oracle(d[a],d[b],d[c]));count+=1
        self.assertEqual(count,3072)
    def test_example_and_worksheet(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual([x["equivalent"] for x in r["cases"]],[True,True,False])
        self.assertEqual(r["cases"][1]["left_branches"],[["A"],["A","B"]])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"equivalent=",z.read("worksheet.txt"));self.assertNotIn(b"equivalent=True",z.read("worksheet.txt"));self.assertIn(b"equivalent=True",z.read("answer-key.txt"))
    def test_invalid(self):
        for s in ("A WITH B","A + B","A AND","A OR E","(A OR B","A B","A and B","A-B","A\nOR B",""*0):
            with self.assertRaises(ValueError):expression(s,["A","B"])
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","logiccards.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("logiccards.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
