import unittest, json, subprocess, sys, tempfile
from pathlib import Path
import benchfold as b
R=Path('verified-run')
class Bench(unittest.TestCase):
 def test_source(self):
  self.assertEqual({k:len(v) for k,v in b.load(Path('data/penguins.csv')).items()},{2007:109,2008:114,2009:119})
 def test_replay(self):
  with tempfile.TemporaryDirectory() as t:
   p=Path(t)/'new'
   b.train(Path('data/penguins.csv'),p)
   for f in R.glob('*.json'): self.assertEqual(f.read_bytes(),(p/f.name).read_bytes())
 def test_cli(self):
  p=subprocess.check_output([sys.executable,'-B','benchfold.py','predict',str(R/'weights.json'),str(R/'example.json')])
  self.assertEqual(p,(R/'example-result.json').read_bytes())
 def test_scores(self):
  x=json.loads((R/'evaluation.json').read_text())
  self.assertEqual(x['holdout'],{'all':115,'bill':107,'size':88})
  self.assertEqual(x['majority'],52)
 def test_invalid_shape(self):
  with self.assertRaises(ValueError):b.predict({},[1])
 def test_invalid_float(self):
  with self.assertRaises(ValueError):b.predict({},[4,3,2,float('nan')])
