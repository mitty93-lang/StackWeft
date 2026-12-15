import json,subprocess,unittest,sys
from pathlib import Path
import contextparcel as c
p=Path('verified-run')
names='emma liam olivia noah ava james mia benjamin sophia lucas'.split()
class Context(unittest.TestCase):
 def cmd(self,*a):return subprocess.run([sys.executable,'-B','contextparcel.py','assemble',str(p/'fixture.json'),str(p/'weights.json'),*a],capture_output=True)
 def test_exact(self):
  a=self.cmd(*names);self.assertEqual((a.returncode,a.stdout),(0,(p/'fixture-result.json').read_bytes()))
 def test_negative_pin(self):
  a=self.cmd('emma','--pin','0'*64);self.assertEqual(a.returncode,2);self.assertIn(b'digest differs',a.stderr)
 def test_budget(self):
  r=json.loads(self.cmd(*names,'--bytes','200').stdout)
  self.assertLessEqual(r['evidence_bytes'],200);self.assertTrue(r['omitted'])
 def test_citations(self):
  a=json.loads(self.cmd('emma').stdout)['evidence'][0]
  self.assertEqual(a['citation']['row_sha256'],c.sha(c.enc(a['public_aggregate_counts']).encode()))
 def test_bad_input(self):self.assertEqual(self.cmd('bad/name').returncode,2)
 def test_model_path(self):
  a=json.loads(self.cmd('liam','--trained').stdout);self.assertIn('archival_reference_next_year_count',a['evidence'][0])
 def test_actual_holdout(self):
  e=c.read(p/'evaluation.json');self.assertEqual(e['heldout_rows'],11038);self.assertLess(e['holdout']['binned'],e['holdout']['last'])
