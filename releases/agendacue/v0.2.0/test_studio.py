import itertools,pathlib,subprocess,sys,tempfile,unittest,zipfile,io
from studio import *
ROOT=Path(__file__).resolve().parent
class Tests(unittest.TestCase):
    def fixture(self):
        return (ROOT/"example.json").read_bytes(),(ROOT/"example-decisions.json").read_bytes()
    def test_reference(self):
        raw=wire({"schema":"agendacue.classroom.v1","title":"Toy","items":[{"id":f"item-{i}","question":f"Question {i}","proposals":[{"id":f"choice-{i}-{j}","text":f"MARK-{i}-{j}"} for j in range(2)]} for i in range(3)]})
        r=inspect(raw);count=0
        for choices in itertools.product(("open","parked",0,1),repeat=3):
            ds=[]
            for i,a in enumerate(choices):
                ds.append({"item":f"item-{i}","disposition":"accepted" if type(a)is int else a,"proposal":f"choice-{i}-{a}" if type(a)is int else None})
            d=wire({"schema":"agendacue.decisions.v1","source_sha256":r["source_sha256"],"review_sha256":r["review_sha256"],"decisions":list(reversed(ds))})
            n=approved(raw,d);self.assertEqual(n["counts"],{"accepted":sum(type(x)is int for x in choices),"open":choices.count("open"),"parked":choices.count("parked")})
            with zipfile.ZipFile(io.BytesIO(export(raw,d))) as z:
                self.assertEqual(set(z.namelist()),{"minutes.json","reader.html","SHA256SUMS"})
                for k in ("minutes.json","reader.html"):
                    b=z.read(k)
                    for i,a in enumerate(choices):
                        for j in range(2):self.assertEqual(f"MARK-{i}-{j}".encode() in b,type(a)is int and a==j)
            count+=1
        self.assertEqual(count,64)
    def test_example(self):
        a,b=self.fixture();r=approved(a,b);self.assertEqual(r,parse((ROOT/"EXPECTED.json").read_bytes()));self.assertEqual([x["disposition"] for x in r["items"]],["accepted","parked","open"])
    def test_invalid(self):
        a,b=self.fixture();d=parse(b)
        for mod in (lambda x:x["decisions"][0].update(disposition="accepted",proposal="forest"),lambda x:x["decisions"][0].update(proposal="garden"),lambda x:x["decisions"].pop(),lambda x:x["decisions"][0].update(item=x["decisions"][1]["item"]),lambda x:x.update(review_sha256="0"*64)):
            x=parse(b);mod(x)
            with self.assertRaises(ValueError):approved(a,wire(x))
        with self.assertRaises(ValueError):approved(a+b"\n",b)
    def test_duplicate_and_html(self):
        a,b=self.fixture();x=parse(a);x["items"][0]["question"]="<script>literal</script>";a=wire(x);r=inspect(a);d=parse(b);d.update(source_sha256=r["source_sha256"],review_sha256=r["review_sha256"])
        with zipfile.ZipFile(io.BytesIO(export(a,wire(d)))) as z:self.assertIn(b"&lt;script&gt;literal&lt;/script&gt;",z.read("reader.html"));self.assertNotIn(b"<script>",z.read("reader.html"))
        with self.assertRaises(ValueError):inspect(b'{"schema":"agendacue.classroom.v1","title":"A","title":"B","items":[]}')
    def test_cli(self):
        a,b=self.fixture();h=approved(a,b)["receipt_sha256"]
        with tempfile.TemporaryDirectory() as t:
            p=pathlib.Path(t)/"minutes.zip"
            def run(mode,receipt=h):return subprocess.run([sys.executable,"-B",str(ROOT/"studio.py"),mode,str(ROOT/"example.json"),str(ROOT/"example-decisions.json"),str(p),"--expected-receipt",receipt],capture_output=True)
            self.assertEqual(run("export","0"*64).returncode,2);self.assertFalse(p.exists());self.assertEqual(run("export").returncode,0);self.assertEqual(run("verify").returncode,0);self.assertEqual(run("export").returncode,2)
            self.assertEqual(p.read_bytes(),export(a,b))
            with zipfile.ZipFile(p) as z:
                for l in z.read("SHA256SUMS").decode().splitlines():
                    h0,k=l.split("  ",1);self.assertEqual(sha(z.read(k)),h0)
            p.write_bytes(b"bad");self.assertEqual(run("verify").returncode,2)
if __name__=="__main__":unittest.main()
