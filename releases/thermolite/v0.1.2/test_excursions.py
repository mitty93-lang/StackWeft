import json,unittest
from pathlib import Path
from datetime import datetime,timedelta
import excursions
class TestOperator(unittest.TestCase):
 def test_modified_archive_is_rejected_before_report(self):
  with self.assertRaises(ValueError):excursions.report(b'other')
 def test_missing_and_gap_do_not_merge(self):
  def make(i, flag):
   at=f'2026-01-01T00:{i:02d}:00Z'
   return {'target_utc':at,'origin_utc':at,'inside':{'estimate_c':flag} if flag is not None else {}}
  self.assertEqual(excursions.episodes([make(0,False),make(15,None),make(30,False)],'estimate_c'),[1,1])
  self.assertEqual(excursions.episodes([make(0,False),make(15,False)],'estimate_c'),[2])
  self.assertEqual(excursions.episodes([make(0,False),make(30,False)],'estimate_c'),[1,1])
