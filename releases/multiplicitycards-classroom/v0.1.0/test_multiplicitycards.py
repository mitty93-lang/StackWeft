import json,tempfile,subprocess,sys,zipfile,io
from itertools import product
from pathlib import Path
from unittest import TestCase,mock
from multiplicitycards import evaluate,bundle,sha
class MultiplicityTests(TestCase):
    def test_exact_native_fragment(self):
        p=Path("upstream/multiplicity-fragment.txt").read_bytes()
        self.assertEqual(sha(p),"e94cd961f1ee40c457733ca28ceb87beca9538c3a5a0e286fcf71f2c0bd38e22")
        self.assertIn(p,Path("multiplicitycards.py").read_bytes())
        self.assertEqual({p.name for p in Path("upstream").iterdir()},{"LICENSE-SYNTHICSOFT-ATTRIBUTION","multiplicity-fragment.txt"})
    def test_independent_symbol_rows(self):
        count=0
        for length in range(7):
            for cards in product("ABCD",repeat=length):
                o={"schema":"stackweft.multiplicitycards.lesson.v1","title":"Invented","cases":[{"id":"x","cards":list(cards)}]}
                got=evaluate(json.dumps(o).encode())["cases"][0]
                counts={a:sum(b==a for b in cards)for a in "ABCD"}
                repeated=[i for i,x in enumerate(cards)if any(y==x for j,y in enumerate(cards)if i!=j)]
                extra=[i for i,x in enumerate(cards)if x in cards[:i]]
                self.assertEqual(got["counts"],counts);self.assertEqual(got["occupied_kinds"],len(set(cards)))
                self.assertEqual(got["singleton_cards"],len(cards)-len(repeated));self.assertEqual(got["repeated_kinds"],len({cards[i]for i in repeated}))
                self.assertEqual(got["repeated_membership_cards"],len(repeated));self.assertEqual(got["extra_copies_beyond_first"],len(extra));count+=1
        self.assertEqual(count,5461)
    def test_example_plain(self):
        raw=Path("EXAMPLE.json").read_bytes();r=evaluate(raw)
        self.assertEqual([x["repeated_membership_cards"]for x in r["cases"]],[5,0,3,0])
        self.assertEqual([x["extra_copies_beyond_first"]for x in r["cases"]],[3,0,2,0])
        self.assertEqual(bundle(raw),Path("EXAMPLE-PACKET.zip").read_bytes())
        with zipfile.ZipFile(io.BytesIO(bundle(raw))) as z:
            self.assertEqual(set(z.namelist()),{"manifest.json","worksheet.txt","answer-key.txt","lesson.json","report.json"})
            self.assertNotIn(b"repeated_membership_cards",z.read("worksheet.txt"));self.assertIn(b"repeated_membership_cards",z.read("answer-key.txt"))
    def test_invalid(self):
        x=json.loads(Path("EXAMPLE.json").read_bytes())
        for bad in ([True],["E"],["AA"],[1],["A"]*13,None):
            x["cases"][0]["cards"]=bad
            with self.assertRaises(ValueError):evaluate(json.dumps(x).encode())
        with self.assertRaises(ValueError):evaluate(b'{"schema":1,"schema":2}')
    def test_actual_replay_and_limit(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"out.zip";raw=Path("EXAMPLE.json").read_bytes()
            run=lambda *a:subprocess.run([sys.executable,"-OB","multiplicitycards.py",*a],capture_output=True)
            self.assertEqual(run("build","EXAMPLE.json",str(p)).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),sha(p.read_bytes())).returncode,0)
            self.assertEqual(run("verify","EXAMPLE.json",str(p),"0"*64).returncode,2)
            with mock.patch("multiplicitycards.MAX_PACKET",16):
                with self.assertRaises(ValueError):bundle(raw)
