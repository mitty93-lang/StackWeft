import itertools,json,unittest,tempfile,subprocess,sys,hashlib,shutil
from pathlib import Path
from html.parser import HTMLParser
from unittest.mock import patch
import labellink as m
H=Path(__file__).resolve().parent
class Parser(HTMLParser):
    def __init__(self):super().__init__();self.tags=[]
    def handle_starttag(self,t,a):self.tags.append((t,dict(a)))
class Test(unittest.TestCase):
    def test_example(self):
        r=json.loads(m.evaluate((H/"EXAMPLE.json").read_bytes())["report.json"]);self.assertEqual(r["before"]["counts"],{"broken-reference":1,"label-target":1,"missing-input-name":2});self.assertEqual(r["after"]["counts"],{"broken-reference":1})
        self.assertEqual(sum(x["count"] for x in r["changes"]["resolved"]),4);self.assertEqual(sum(x["count"] for x in r["changes"]["introduced"]),1)
    def test_independent_actual_markup(self):
        modes=list(itertools.product(("linked","missing","incorrect-target"),("linked","unlinked","missing-target")));n=0
        for a,b in itertools.product(modes,repeat=2):
            c={"id":"toy","label":"Paper <shape>","description":"Toy & hint","before":dict(zip(("label_mode","description_mode"),a)),"after":dict(zip(("label_mode","description_mode"),b))}
            o={"schema":m.SCHEMA,"title":"Fiction","controls":[c]};files=m.evaluate(json.dumps(o).encode());r=json.loads(files["report.json"])
            for stage in ("before","after"):
                p=Parser();p.feed(files[stage+".html"].decode());ids={attrs["id"]:t for t,attrs in p.tags if "id" in attrs};control=next(attrs for t,attrs in p.tags if t=="input");labels=[attrs for t,attrs in p.tags if t=="label"]
                want={};name=any(x.get("for")==control["id"] for x in labels)
                if not name:want["missing-input-name"]=1
                if any(ids.get(x["for"])!="input" for x in labels):want["label-target"]=1
                if control.get("aria-describedby") and control["aria-describedby"] not in ids:want["broken-reference"]=1
                self.assertEqual(r[stage]["counts"],want);self.assertFalse(any(t in ("script","form","iframe","img") for t,_ in p.tags));self.assertIn("readonly",control);n+=1
        self.assertEqual(n,162)
    def test_cli_bound(self):
        with tempfile.TemporaryDirectory() as d:
            src=H/"EXAMPLE.json";out=Path(d)/"p.zip";base=[sys.executable,"-B",str(H/"labellink.py")]
            pin=subprocess.check_output(base+["build",str(src),str(out)],text=True).strip();self.assertEqual(out.read_bytes(),(H/"EXAMPLE-PACKET.zip").read_bytes());subprocess.check_call(base+["verify",str(src),str(out),pin]);out.write_bytes(out.read_bytes()+b"x")
            self.assertEqual(subprocess.run(base+["verify",str(src),str(out),hashlib.sha256(out.read_bytes()).hexdigest()],capture_output=True).returncode,2)
            blocked=Path(d)/"blocked.zip"
            with patch.object(m,"MAX_PACKET",32),patch.object(sys,"argv",["labellink.py","build",str(src),str(blocked)]):self.assertEqual(m.main(),2)
            self.assertFalse(blocked.exists())
    def test_invalid(self):
        o=json.loads((H/"EXAMPLE.json").read_bytes());o["controls"][0]["before"]["label_mode"]="arbitrary"
        with self.assertRaises(ValueError):m.evaluate(json.dumps(o).encode())
    def test_optimized_manifest_guards(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);copy=d/"copy";shutil.copytree(H,copy,ignore=shutil.ignore_patterns("__pycache__"));manifest=copy/"SHA256SUMS";original=manifest.read_bytes()
            def reject(tag):
                out=d/(tag+".zip");r=subprocess.run([sys.executable,"-OB",str(copy/"package.py"),str(out)],capture_output=True);self.assertNotEqual(r.returncode,0);self.assertFalse(out.exists())
            manifest.unlink();reject("absent");manifest.mkdir();reject("directory");manifest.rmdir()
            outside=d/"exact";outside.write_bytes(original);manifest.symlink_to(outside);reject("symlink");manifest.unlink()
            manifest.write_bytes(b"".join(line for line in original.splitlines(keepends=True) if not line.endswith(b"  labellink.py\n")));reject("omission")
            manifest.write_bytes(original);subprocess.check_call([sys.executable,"-OB",str(copy/"package.py"),str(d/"valid.zip")])
if __name__=="__main__":unittest.main()
