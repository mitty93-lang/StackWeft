import ast,json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from wordlayers import evaluate,bundle,sha
class LayerTests(TestCase):
    def test_exact_native_fragment(self):
        p=Path("upstream/word_arithmetic.py").read_bytes();t=ast.parse(p.decode())
        self.assertEqual(sha(p),"a0d17f2808c749ff28bf524720d157ee2c7636d80eb30b4268cf445defb6072b")
        self.assertEqual([type(x).__name__ for x in t.body],["FunctionDef","ClassDef","FunctionDef"])
        self.assertEqual([m.name for m in t.body[1].body],["__init__","hidden","text"])
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE","PROVENANCE.md","word_arithmetic.py"})
    def test_independent_masks(self):
        count=0
        for bits,words in product(product((False,True),repeat=5),(" plain  word ","", "é", " two   words ")):
            layer={"hidden":bits[0],"pieces":["sun",{"hidden":bits[1],"pieces":[words,{"hidden":bits[2],"pieces":["moon"]}]},"cloud",{"hidden":bits[3],"pieces":[" rain",{"hidden":bits[4],"pieces":["wind"]}]}]}
            o={"schema":"stackweft.wordlayers.lesson.v1","title":"invented","cards":[{"id":"card","layers":layer}]}
            got=evaluate(json.dumps(o).encode())["cards"][0]
            # Independent flat sequence with ancestor inclusion masks
            pieces=[("sun",(0,)),(words,(0,1)),("moon",(0,1,2)),("cloud",(0,)),("rain",(0,3)),("wind",(0,3,4))]
            all_words=" ".join(" ".join(w for w,_ in pieces).split())
            visible=" ".join(" ".join(w for w,anc in pieces if not any(bits[i]for i in anc)).split())
            self.assertEqual(got["all_text"],all_words);self.assertEqual(got["visible_text"],visible)
            self.assertEqual(got["all_word_count"],len(all_words.split()));self.assertEqual(got["visible_word_count"],len(visible.split()))
            self.assertEqual(got["same_text"],all_words==visible);count+=1
        self.assertEqual(count,128)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual(r["cards"][0]["visible_text"],"sun cloud rain")
        self.assertEqual(r["cards"][1]["visible_text"],"")
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"visible_word_count",z.read("worksheet.txt"));self.assertIn(b"visible_word_count",z.read("answer-key.txt"))
        x=json.loads(raw);x["cards"][0]["layers"]["pieces"]=["![literal](https://example.invalid) <b>plain</b>"]
        with zipfile.ZipFile(io.BytesIO(bundle(json.dumps(x).encode()))) as z:self.assertIn(b"![literal]",z.read("worksheet.txt"));self.assertNotIn("worksheet.md",z.namelist())
    def test_invalid(self):
        o=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in (None,1,"true",[]):
            o["cards"][0]["layers"]["hidden"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(o).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","wordlayers.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("wordlayers.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
