# SPDX-License-Identifier: MIT
import json
import subprocess
import sys
import unittest
from batch_spindle import jobs,plan
from window_tally import compare

class WindowTallyTests(unittest.TestCase):
    def cli(self,*windows):
        return subprocess.run([sys.executable,"window_tally.py","example.jsonl",
                               "--tokens","20","--windows",*windows],capture_output=True,text=True)

    def test_cli_and_attribution(self):
        proc=self.cli("1","2","4")
        self.assertEqual(proc.returncode,0,proc.stderr)
        self.assertIn("Adam Joseph Rivers",proc.stderr)
        values=json.loads(proc.stdout)
        self.assertEqual([r["batch_count"] for r in values["measurements"]],[4,2,2])
        self.assertEqual([r["padding_tokens"] for r in values["measurements"]],[0,18,0])

    def test_duplicate_and_zero_empty_output(self):
        for windows in (("1","1"),("0",)):
            p=self.cli(*windows)
            self.assertEqual(p.returncode,2)
            self.assertEqual(p.stdout,"")

    def test_regression_against_planner(self):
        with open("example.jsonl","rb") as stream: rows=list(jobs(stream))
        for item in compare(rows,20,3,[1,2,3,4])["measurements"]:
            result=plan(rows,20,3,item["window_size"])
            self.assertEqual(item["batch_count"],result["batch_count"])
            self.assertEqual(item["padding_tokens"],result["padding_tokens"])
