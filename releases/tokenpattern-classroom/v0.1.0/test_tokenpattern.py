import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from tokenpattern import evaluate,bundle,sha
class TokenTests(TestCase):
    def test_exact_native_fragment(self):
        p=Path("upstream/token_arithmetic.py").read_bytes();t=ast.parse(p.decode())
        self.assertEqual(sha(p),"6549593a2f9235969687a2663a8e5e00702c9b444d8ceba4a2fc39de2017329a")
        self.assertEqual([type(x).__name__ for x in t.body],["Import","Assign","Assign","FunctionDef"])
        self.assertEqual([sha(ast.get_source_segment(p.decode(),n).encode())for n in t.body[1:]],["2b423baf0fac5bfd7ba1581d84740d7c11c808577e1c400af3634ab9fb44d0df","c660b3a9fc17864d6c0552adfb0d82d2d351c528217819a5c7233b5648f44ce6","7cee3aaf3b6fafef700748ecea6e95ac359d6be620e938fa2197ea2d1653646c"])
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","PROVENANCE.md","token_arithmetic.py"})
    def test_independent_lexical_scanner(self):
        count=0
        stop={"the","and","this","one"}
        for parts,marker in product(product(("The","maple","x1","ab1","plot_x","12seed","_","Z"*32),repeat=2),(False,True)):
            t=("  .. "if marker else "")+" ".join(parts)
            if len(t)>64:continue
            o={"schema":"stackweft.tokenpattern.lesson.v1","title":"Invented","cards":[{"id":"x","line":t}]}
            got=evaluate(json.dumps(o).encode())["cards"][0]
            text=t.lower();i=0;expected=[]
            while i<len(text):
                if not ("a"<=text[i]<="z"):i+=1;continue
                end=i+1
                while end<len(text) and end-i<30 and (text[end].isalnum()or text[end]=="_"):end+=1
                if end-i<3:i+=1;continue
                w=text[i:end];reason="line-marker"if marker else "fixed-word"if w in stop else "fixed-prefix"if w.startswith("plot_")else "retained"
                expected.append({"token":w,"start":i+1,"end":end,"reason":reason});i=end
            self.assertEqual(got["tokens"],expected);self.assertEqual(got["line_omitted"],marker)
            self.assertEqual(got["retained"],[x["token"]for x in expected if x["reason"]=="retained"]);count+=1
        self.assertEqual(count,126)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual(r["cards"][0]["retained"],["maple","x12","blue"]);self.assertTrue(r["cards"][1]["line_omitted"])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"retained_count",z.read("worksheet.txt"));self.assertIn(b"retained_count",z.read("answer-key.txt"))
    def test_invalid(self):
        x=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in (True,None,"some/path","x:y","a\nb","é","A"*65):
            x["cards"][0]["line"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(x).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","tokenpattern.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("tokenpattern.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
