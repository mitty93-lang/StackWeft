import unittest,sys,json
from pathlib import Path
import review_plan as r
P=Path(__file__).resolve().parent
class Plans(unittest.TestCase):
 def test_real_bundled_input_exact(self):
  doc=r.b.read(P/'verified-run/example.json');previous=r.b.read(P/'evidence/triage-example.json')
  result=r.handoff(doc,previous,r.policy(r.PIN),r.PIN,1)
  self.assertFalse(result['dispatch_performed'])
  self.assertEqual(len(result['selected']),min(1,len([x for x in previous['review_queue'] if x['calibration'] is not None])))
  for receipt in (previous|{'batch_sha256':'a'*64},previous|{'review_queue':[]}):
   with self.assertRaises(ValueError):r.handoff(doc,receipt,r.policy(r.PIN),r.PIN,1)
 def test_user_cli_round_trip(self):
  import contextlib,io
  from unittest.mock import patch
  argv=['review_plan.py',str(P/'verified-run/example.json'),str(P/'evidence/triage-example.json'),r.PIN,'1']
  output=io.StringIO()
  with patch.object(sys,'argv',argv),contextlib.redirect_stdout(output):r.main()
  self.assertEqual(json.loads(output.getvalue())['capacity'],1)
 def test_host_first_round(self):
  self.assertEqual(list(r.order([('A',1),('B',1),('C',2),('D',2),('E',3)])),['A','C','E','B','D'])
