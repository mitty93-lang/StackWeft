import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from titlemark import evaluate,bundle,sha
class TitleTests(TestCase):
    def test_exact_native_fragment(self):
        p=Path("upstream/title_arithmetic.py").read_bytes();t=ast.parse(p.decode())
        self.assertEqual(sha(p),"ad96418bdfd1887e97ae5df8b3ab1fd9678e730e6280f2690d9c40851387de44")
        self.assertEqual([type(x).__name__ for x in t.body],["Import","FunctionDef"])
        self.assertEqual(sha(ast.get_source_segment(p.decode(),t.body[1]).encode()),"97cd877bfd175ec6f5da652ac8d39c1be6639710f85e7c2368c9c770290da3f6")
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","NOTICE","PROVENANCE.md","title_arithmetic.py"})
    def test_independent_line_witnesses(self):
        count=0
        for lines in product(("","  ","A title",".. note",":hint","===","--","=-="),repeat=3):
            o={"schema":"stackweft.titlemark.lesson.v1","title":"invented","cards":[{"id":"x","lines":list(lines)}]}
            got=evaluate(json.dumps(o).encode())["cards"][0]
            t=[x.strip()for x in lines];marked=[]
            for i in range(2):
                if not t[i] or t[i][0] in ".:":continue
                nxt=t[i+1]
                if len(nxt)>=3 and all(x=="=" or x=="-"for x in nxt):marked.append(i+1)
            fb=[i+1 for i,x in enumerate(t)if x and x[0] not in ".:="]
            selected=(marked or fb or [None])[0]
            self.assertEqual(got["marked_candidates"],marked);self.assertEqual(got["fallback_candidate"],fb[0]if fb else None)
            self.assertEqual(got["selected_line"],selected);self.assertEqual(got["selected_text"],t[selected-1]if selected else "")
            self.assertEqual(got["reason"],"marked"if marked else "fallback"if fb else "none");count+=1
        self.assertEqual(count,512)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual([x["selected_line"]for x in r["cards"]],[4,4,None,1])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"selected_line",z.read("worksheet.txt"));self.assertIn(b"selected_line",z.read("answer-key.txt"))
        x=json.loads(raw);x["cards"][0]["lines"]=["![literal](https://example.invalid)","==="]
        with zipfile.ZipFile(io.BytesIO(bundle(json.dumps(x).encode()))) as z:self.assertIn(b"![literal]",z.read("worksheet.txt"));self.assertNotIn("worksheet.md",z.namelist())
    def test_invalid(self):
        o=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in (["a\nb"],[None],[],["x"*65],["a"]*13):
            o["cards"][0]["lines"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(o).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","titlemark.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("titlemark.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
