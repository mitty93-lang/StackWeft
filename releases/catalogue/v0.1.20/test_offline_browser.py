"""Tests for the StackWeft offline market browser."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from offline_browser import make, SCRIPT, STYLE
from stackweft import read_catalogue
from base64 import b64encode

ROOT=Path(__file__).resolve().parent
FILE=ROOT/"catalogue-v0.1.20.json"


class BrowserTests(unittest.TestCase):
    def setUp(self):
        self.data=read_catalogue(FILE)

    def test_new_offerings(self):
        a=json.loads((ROOT/"cross-domain-round7.json").read_text())
        self.assertEqual(a,self.data["offerings"][256:286])
        cats={r["id"]:r for r in self.data["categories"]}
        hits=[cats[o["category_ids"][0]] for o in a]
        self.assertEqual(len({x["domain"] for x in hits}),30)
        self.assertEqual({x["type"] for x in hits},{"product","service","resource","tool"})

    def test_contains_every_category_and_exact_source(self):
        view=make(self.data,"a"*64)
        self.assertEqual(view.count("<article "),181)
        self.assertEqual(view.count('data-named="false"'),0)
        self.assertIn('id="SW-27-03"',view)
        self.assertIn('href="https://www.saruav.pl/"',view)

    def test_escape_content(self):
        d=copy.deepcopy(self.data)
        d["categories"][0]["name"]='</h2><script>alert(1)</script>'
        page=make(d,"a"*64)
        self.assertNotIn("<script>alert",page)
        self.assertIn("&lt;script&gt;alert",page)

    def test_exact_policy_hashes(self):
        view=make(self.data,"b"*64)
        for a in (SCRIPT,STYLE):
            sig=b64encode(hashlib.sha256(a.encode()).digest()).decode()
            self.assertIn("'sha256-"+sig+"'",view)
        self.assertIn("default-src 'none'",view)

    def test_cli_deterministic_and_refuses_overwrite(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/"a.html",Path(t)/"b.html"
            c=[sys.executable,str(ROOT/"offline_browser.py")]
            for dest in (a,b):subprocess.run(c+[str(dest)],check=True,capture_output=True)
            self.assertEqual(a.read_bytes(),b.read_bytes())
            self.assertIn(hashlib.sha256(FILE.read_bytes()).hexdigest(),a.read_text())
            self.assertEqual(subprocess.run(c+[str(a)],capture_output=True).returncode,2)

    def test_invalid_catalogue_emits_no_file(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/"input.json",Path(t)/"a.html"
            a.write_text('{"categories":[],"categories":[]}')
            p=subprocess.run([sys.executable,str(ROOT/"offline_browser.py"),str(b),"--catalogue",str(a)],capture_output=True)
            self.assertEqual(p.returncode,2)
            self.assertFalse(b.exists())
