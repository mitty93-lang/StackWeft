import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import permutations,product
from pathlib import Path
from unittest import TestCase,mock
from parallelorder import evaluate,bundle,sha
class AlignmentTests(TestCase):
    def test_native_fragment(self):
        p=Path("upstream/alignment_arithmetic.py").read_bytes();t=ast.parse(p.decode())
        self.assertEqual(sha(p),"8d157637b75e776dfa4f0d2472c6c18c085d96ccb8f19912d6e20f27ed35373f")
        self.assertEqual([type(x).__name__ for x in t.body],["Import","Assign","FunctionDef","FunctionDef","FunctionDef"])
        self.assertEqual([n.name for n in t.body if isinstance(n,ast.FunctionDef)],["sha","norm","audit"])
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","alignment_arithmetic.py"})
    def test_independent_order_cells(self):
        count=0
        names=[12,25,38]
        before=[{"id":k,"panels":[f"cell-{i}-{j}"for j in range(6)]}for i,k in enumerate(names)]
        for ords,mask in product(permutations(names),range(64)):
            after=[{"id":k,"panels":next(r["panels"][:]for r in before if r["id"]==k)}for k in ords]
            row=next(r for r in after if r["id"]==25)
            for j in range(6):
                if mask&(1<<j):row["panels"][j]+=" x"
            o={"schema":"stackweft.parallelorder.lesson.v1","title":"invented","before":before,"after":after}
            result=evaluate(json.dumps(o).encode())
            self.assertEqual(result["same_order"],list(ords)==names);self.assertEqual(result["same_text_by_id"],mask==0)
            for i,r in enumerate(result["rows"]):
                self.assertEqual(r["before_position"],i+1);self.assertEqual(r["after_position"],ords.index(names[i])+1)
                self.assertEqual(r["moved"],ords.index(names[i])!=i)
                expected=[c for j,c in enumerate("ABCDEF")if before[i]["panels"][j]!=next(x["panels"][j]for x in after if x["id"]==names[i])]
                self.assertEqual(r["changed_panels"],expected)
            count+=1
        self.assertEqual(count,384)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual(r["rows"][1]["changed_panels"],["B"]);self.assertFalse(r["same_order"]);self.assertFalse(r["same_text_by_id"])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"changed_panels",z.read("worksheet.txt"));self.assertIn(b"changed_panels",z.read("answer-key.txt"))
    def test_invalid(self):
        o=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in (True,100,0,1.2):
            o["after"][0]["id"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(o).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","parallelorder.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("parallelorder.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
