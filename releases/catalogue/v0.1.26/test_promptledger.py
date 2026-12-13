import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from promptledger import compare, digest, read, render, validate

ROOT = Path(__file__).resolve().parent
OLD = read(ROOT/"v1.json")
NEW = read(ROOT/"v2.json")


class PromptLedgerTests(unittest.TestCase):
    def test_static_and_nonrecursive(self):
        self.assertEqual(render(OLD,{"title":"{{style}} $(x)"}),
                         "Title: {{style}} $(x)\nStyle: plain")

    def test_optional_change_requires_review_not_caller_edit(self):
        d=compare(OLD,NEW)
        self.assertTrue(d["input_compatible"])
        self.assertIn({"kind":"added_optional","name":"length"},d["additive"])
        self.assertIn({"kind":"changed_body"},d["review"])

    def test_breaking_change_types(self):
        a={"schema":1,"id":"demo","version":"1.0.0","body":"{{x}} {{y}}",
           "variables":{"x":{"required":False,"default":"x"},"y":{"required":True}}}
        b={"schema":1,"id":"demo","version":"2.0.0","body":"{{x}} {{z}}",
           "variables":{"x":{"required":True},"z":{"required":True}}}
        d=compare(a,b)
        self.assertFalse(d["input_compatible"])
        self.assertEqual({x["kind"] for x in d["breaking"]},
                         {"became_required","removed_variable","added_required"})

    def test_invalid_shape_and_placeholders(self):
        for body in ("{{ title! }}", "{{{title}}}", "{{ style }}", "{{title}} {{style}} }}"):
            with self.subTest(body=body),self.assertRaises(ValueError):
                validate({**OLD,"body":body})
        with self.assertRaises(ValueError):
            validate({**OLD,"schema":True})

    def test_unknown_missing_and_nonstring_values(self):
        for values in ({}, {"title":[]}, {"title":"x","length":"y"}):
            with self.subTest(values=values),self.assertRaises(ValueError):
                render(OLD,values)

    def test_stable_digest_version_order_and_defaults(self):
        self.assertEqual(digest(OLD),digest(dict(reversed(list(OLD.items())))))
        with self.assertRaises(ValueError):
            compare(NEW,OLD)
        d=compare(OLD,{**OLD,"version":"1.0.1","variables":{
            **OLD["variables"],"style":{"required":False,"default":"formal"}}})
        self.assertEqual(d["review"],[{"kind":"changed_default","name":"style"}])

    def test_output_bound_and_duplicate_json(self):
        contract={**OLD,"body":("{{title}}"*10)+"{{style}}"}
        with self.assertRaises(ValueError):
            render(contract,{"title":"x"*60_000})
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"duplicate.json"
            for payload in ('{"x":"one","x":"two"}','{"x":1.25}','{"x":'+("1"*30)+'}'):
                p.write_text(payload)
                with self.assertRaises(ValueError):
                    read(p)

    def test_cli_validated_pin_and_mismatch(self):
        cmd=[sys.executable,str(ROOT/"promptledger.py"),"render",
             str(ROOT/"v2.json"),str(ROOT/"values.json"),"--expect-sha256"]
        r=subprocess.run(cmd+[digest(NEW)],text=True,capture_output=True,check=True)
        self.assertIn("Length: short",json.loads(r.stdout)["rendered"])
        r=subprocess.run(cmd+["0"*64],text=True,capture_output=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(r.stdout,"")

    def test_cli_breaking_exit(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"breaking.json"
            p.write_text(json.dumps({**OLD,"version":"3.0.0","body":"{{title}}",
                                     "variables":{"title":{"required":True}}}))
            cmd=[sys.executable,str(ROOT/"promptledger.py"),"compare",str(ROOT/"v1.json"),
                 str(p),"--fail-on-breaking"]
            r=subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,3)
            self.assertFalse(json.loads(r.stdout)["input_compatible"])


if __name__=="__main__":
    unittest.main()
