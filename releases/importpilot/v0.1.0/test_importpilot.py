import json,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
from importpilot import digest,rewrite
from demo_workflow import native
P=Path(__file__).parent
class Pilot(unittest.TestCase):
    def test_comments_strings_and_aliases(self):
        raw="α = 'import old' # old\r\nimport old, other\r\nimport old as alias\r\nfrom old import f\r\n".encode()
        out,n=rewrite(raw,"old","new")
        self.assertEqual(3,n)
        self.assertEqual(raw.replace(b"import old,",b"import new as old,").replace(b"import old as",b"import new as").replace(b"from old",b"from new"),out)
    def test_ambiguous_forms_rejected(self):
        for raw in (b"import old.inner",b"from .old import f",b"from old import *",b"import old; __import__('old')",b"import old; importlib.import_module('old')"):
            with self.subTest(raw=raw),self.assertRaises(ValueError): rewrite(raw,"old","new")
    def test_invalid_hash_and_syntax_preserve_destination(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/"source.py";out=Path(tmp)/"target.py"
            source.write_bytes(b"import old\ndef x(:")
            for pin in ("0"*64,digest(source.read_bytes())):
                v=subprocess.run([sys.executable,str(P/"importpilot.py"),str(source),"old","new",
                    "--sha256",pin,"--out",str(out)],capture_output=True,timeout=8)
                self.assertEqual(2,v.returncode);self.assertFalse(out.exists())
    def test_real_native_module_relocation(self):
        with tempfile.TemporaryDirectory() as tmp:
            w=Path(tmp)
            shutil.copyfile(P/"localbatch.py",w/"servingcore.py")
            shutil.copytree(P/"vendor",w/"vendor")
            orig=P/"demo_workflow.py"
            self.assertEqual("8fbbdbeb718420bd7e0981759673857d6dd226ef8364bcc2ec873846afb8e6e7",digest(orig.read_bytes()))
            changed=w/"demo_workflow.py"
            call=[sys.executable,str(P/"importpilot.py"),str(orig),"localbatch","servingcore",
                   "--sha256",digest(orig.read_bytes()),"--out",str(changed)]
            r=subprocess.run(call,capture_output=True,timeout=10)
            self.assertEqual(0,r.returncode,r.stderr.decode())
            self.assertEqual("6dd358e71fc661132838c9fe5d6e1e9c807bdaea62fb49911a7ad6dec2884733",digest(changed.read_bytes()))
            c=subprocess.run(call,capture_output=True,timeout=10)
            self.assertEqual(2,c.returncode)
            driver="""from demo_workflow import b
import json, sys
from pathlib import Path
d=Path(sys.argv[1])
pack=d/'models/sparseloom-published'
pin=json.loads((d/'pins.json').read_text())['sparseloom-published']
c=b.open_db(Path('jobs.sqlite'),init=True)
b.register(c,'sparseloom','published',pack,pin)
b.promote(c,'sparseloom','published')
b.submit(c,'real','sparseloom',b.decode((d/'sparseloom-batch.json').read_bytes()))
sys.stdout.buffer.write(b.enc(b.run(c,'real')))
"""
            (w/"driver.py").write_text(driver)
            result=json.loads(subprocess.check_output([sys.executable,"-B","driver.py",str(P.resolve()/"demo")],cwd=w,timeout=20))
            self.assertEqual(237,result["receipt"]["rows"])
            self.assertEqual("3acdbd0292b9c5af5946266ad7dd02790be6a4ac247d164b823e20e636666e88",result["receipt"]["result_sha256"])
            self.assertEqual(native("sparseloom",P.resolve()/"demo/models/sparseloom-published",P.resolve()/"demo/sparseloom-batch.json",w),result["result"])
