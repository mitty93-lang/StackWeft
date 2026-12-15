import json,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
H=Path(__file__).parent
class Replay(unittest.TestCase):
 def cli(self,name,action,out,plan=None):
    p=H/'data'/name
    return subprocess.run([sys.executable,'-B',str(H/'weatherreplay.py'),action,str(plan or p/'fixture-plan.json'),str(p/'2023-month.txt.gz'),str(p/'2024-month.txt.gz'),str(out)],capture_output=True,timeout=12)
 def test_positive_episode_coverage_differs_from_heat_only(self):
    with tempfile.TemporaryDirectory() as d:
      z=Path(d)/'out.zip';r=self.cli('asheville','produce',z)
      self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(r.stdout,(H/'data/asheville/FIXTURE-RESULT.json').read_bytes())
      s=json.loads(r.stdout)
      self.assertEqual(s['chosen_counts'],{'hot-bright':1,'warm-humid':1,'reference':1})
      self.assertEqual(s['heat_only_baseline_counts'],{'hot-bright':0,'warm-humid':0,'reference':3})
      self.assertEqual(s['reference_coverage']['qc_failed_days'],6)
      self.assertEqual(self.cli('asheville','verify',z).stdout,r.stdout)
 def test_real_shortfall_is_hold_not_synthetic_fill(self):
    with tempfile.TemporaryDirectory() as d:
      z=Path(d)/'out.zip';r=self.cli('austin','produce',z)
      self.assertEqual(r.returncode,3,r.stderr);self.assertEqual(r.stdout,(H/'data/austin/FIXTURE-RESULT.json').read_bytes())
      self.assertEqual(json.loads(r.stdout)['chosen_counts'],{'hot-bright':0,'warm-humid':1,'reference':2})
      with zipfile.ZipFile(z) as f:self.assertEqual(len(f.namelist()),4)
 def test_bad_source_pin_rejected_without_archive(self):
    with tempfile.TemporaryDirectory() as d:
      z=Path(d)/'out.zip';p=Path(d)/'plan.json';a=json.loads((H/'data/asheville/fixture-plan.json').read_bytes());a['source_reference_sha256']='0'*64;p.write_text(json.dumps(a))
      r=self.cli('asheville','produce',z,p);self.assertEqual(r.returncode,2);self.assertIn(b'SHA-256 mismatch',r.stderr);self.assertFalse(z.exists())
 def test_existing_and_tampered_archive(self):
    with tempfile.TemporaryDirectory() as d:
      z=Path(d)/'out.zip';self.assertEqual(self.cli('asheville','produce',z).returncode,0);current=z.read_bytes()
      self.assertEqual(self.cli('asheville','produce',z).returncode,2);self.assertEqual(current,z.read_bytes())
      z.write_bytes(current+b'!');self.assertEqual(self.cli('asheville','verify',z).returncode,2)
 def test_hour_end_offsets_preserve_physical_day_and_coverage(self):
    import gzip
    from weatherreplay import days
    f=H/'data/asheville/2024-month.txt.gz';b=gzip.decompress(f.read_bytes());rows=b.splitlines()
    self.assertEqual(rows[0].split()[1:3],[b'20240801',b'0100'])
    self.assertEqual(rows[-1].split()[1:3],[b'20240901',b'0000'])
    d,p=days(b,'53877',2024,8)
    self.assertEqual(list(d)[0],'2024-08-01');self.assertEqual(list(d)[-1],'2024-08-31');self.assertEqual(p['complete_qc_days'],31)
    with self.assertRaisesRegex(ValueError,'duplicate UTC'):days(b+rows[0]+b'\n','53877',2024,8)
