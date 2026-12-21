import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from practice import validate,replay,playbook

ROOT=Path(__file__).resolve().parent
ROWS=json.loads((ROOT/"matrix.json").read_text())

class TestPractice(unittest.TestCase):
    def test_clean_cli(self):
        result=subprocess.run([sys.executable,"-B",str(ROOT/"practice.py"),str(ROOT/"matrix.json")],capture_output=True)
        self.assertEqual(result.returncode,0,result.stderr)
        report=json.loads(result.stdout)
        self.assertEqual((report["eligible_practice"],report["eligible_held_out"]),(4,12))
        scores=report["replay"]["scores"]
        self.assertEqual([scores[k]["correct"] for k in ("always_joke","always_direct","intent_first")],[3,7,12])
        self.assertEqual(scores["intent_first"]["hard_failures"],[])
        self.assertEqual(len(scores["always_joke"]["hard_failures"]),8)

    def test_group_family_and_duplicates(self):
        for key in ("source_group","family","id"):
            alternate=copy.deepcopy(ROWS)
            alternate[-1][key]=alternate[0][key]
            with self.assertRaises(ValueError):validate(alternate)
        row={**ROWS[0],"id":"dup","situation":ROWS[0]["situation"].upper()}
        with self.assertRaises(ValueError):validate([ROWS[0],row])

    def test_rights_quarantine_and_privacy(self):
        missing={**ROWS[0],"rights_locator":None}
        self.assertEqual(validate([missing]),([], [{"id":"p1","reason":"missing_or_unapproved_rights"}]))
        external={**ROWS[0],"content_kind":"observed_public_transcript",
                  "rights_status":"US_Government_work_public_use_permitted_original_mission_transcript_only"}
        self.assertEqual(validate([external])[1][0]["reason"],"external_source_metadata_only")
        with self.assertRaises(ValueError):validate([{**ROWS[0],"reason":"fixture@example.org"}])
        with self.assertRaises(ValueError):validate([{**ROWS[0],"beat":"oops\u0001"}])

    def test_precedence_and_practice_excluded(self):
        self.assertEqual(playbook({"stop","playful","consent_humor","literal"}),"stop")
        self.assertEqual(playbook({"correction","playful","consent_humor"}),"direct")
        self.assertEqual(playbook({"playful","consent_humor"}),"joke")
        rows,_=validate(ROWS);self.assertEqual(replay(rows)["held_out_cases"],12)

if __name__=="__main__":unittest.main()
