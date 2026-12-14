import unittest, json, tempfile, subprocess, sys
from pathlib import Path
import catalogwire as c
R=Path('verified-run')
class Catalog(unittest.TestCase):
 def test_uri(self):
  self.assertTrue(c.uri('2020-01-01','2021-01-01',5.5).startswith(c.API+'?format=csv&'))
 def test_bad_uri(self):
  with self.assertRaises(ValueError):c.uri('2021-01-01','2020-01-01',5.5)
 def test_typed(self):
  a=c.read(R/'example.csv');self.assertEqual(len(a),16);self.assertIsInstance(a[0],c.Event)
 def test_filter(self):
  a=c.read(R/'example.csv');d=c.day(a[0].timestamp[:10]).isoformat();self.assertIn(a[0],c.select(a,d,d,5.5))
 def test_inspect(self):
  p=subprocess.check_output([sys.executable,'-B','catalogwire.py','inspect',str(R/'example.csv'),'--weights',str(R/'weights.json')]);self.assertEqual(p,(R/'example-result.json').read_bytes())
 def test_duplicate(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'dup.csv';f=(R/'example.csv').read_text();p.write_text(f+f.splitlines()[1]+'\n')
   with self.assertRaises(ValueError):c.read(p)
 def test_eval(self):
  e=json.loads((R/'evaluation.json').read_text());self.assertEqual(e['counts'],[1876,446,520]);self.assertLess(e['holdout'][e['selected']],e['baseline'])
