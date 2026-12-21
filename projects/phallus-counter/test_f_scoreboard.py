import json
from pathlib import Path
import subprocess
import sys
import unittest
from f_scoreboard import Scoreboard

def event(key, *codes):
    return dict(event_id=key, f_codes=list(codes))

class Tests(unittest.TestCase):
    def test_counts_and_clean_reset(self):
        s = Scoreboard()
        for row, expected in [
            (event("a","F001","F136","F001"),(3,0)),
            (event("b","F050"),(4,1)),
            (event("c"),(4,1)),
            (event("d","F110"),(5,1)),
            (event("e","F001"),(6,2)),
        ]:
            self.assertTrue(s.add(row))
            self.assertEqual((s.donkey_punch,s.mushroom_stamp),expected)

    def test_duplicate_nonmutation(self):
        s = Scoreboard()
        s.add(event("a","F001","F002"))
        s.add(event("b"))
        self.assertFalse(s.add(event("a","F002","F001")))
        with self.assertRaises(ValueError):
            s.add(event("a","F002"))
        s.add(event("c","F002"))
        self.assertEqual(s.totals(),dict(donkey_punch=3,mushroom_stamp=0,visible_replies=3))

    def test_reject_malformed_codes(self):
        s = Scoreboard()
        for bad in ("F000","F137","F0","f001","F001\n","F1000",1,None):
            with self.assertRaises(ValueError):
                s.add(event("a",bad))
        self.assertEqual(s.totals(),dict(donkey_punch=0,mushroom_stamp=0,visible_replies=0))

    def test_cli(self):
        cli = Path(__file__).with_name("f_scoreboard.py")
        data = "\n".join(map(json.dumps,[event("a","F001"),event("b","F002")]))
        done = subprocess.run([sys.executable,str(cli),"-"],input=data,text=True,capture_output=True,check=True)
        self.assertEqual(json.loads(done.stdout),dict(donkey_punch=2,mushroom_stamp=1,visible_replies=2))

if __name__ == "__main__":
    unittest.main()
