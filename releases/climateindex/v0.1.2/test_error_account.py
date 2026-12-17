import hashlib,json,subprocess,sys,unittest
from pathlib import Path
from decimal import Decimal
P=Path(__file__).resolve().parent
class Explain(unittest.TestCase):
 def test_exact_noaa_accounting(self):
  raw=(P/'evidence/vintage-audit.json').read_bytes();pin=hashlib.sha256(raw).hexdigest()
  args=[sys.executable,'-B',str(P/'error_account.py'),str(P/'evidence/vintage-audit.json'),pin]
  run=subprocess.run(args,capture_output=True)
  self.assertEqual(run.returncode,0,run.stderr)
  self.assertEqual(run.stdout,(P/'evidence/error-account.json').read_bytes())
  out=json.loads(run.stdout);d=json.loads(raw)
  public=sum(abs(Decimal(str(r['observed_f']))-Decimal(str(r['reference_f']['pooled'])))-abs(Decimal(str(r['observed_f']))-Decimal(str(r['reference_f']['linear40']))) for r in d['later']['rows'])
  self.assertEqual(public,Decimal(out['annual_absolute_error_difference_f']))
  self.assertEqual(sum(x['months'] for x in out['quarters']),12)
  self.assertFalse(out['default_changed'] or out['refit_performed'])
  v=subprocess.run(args+['--verify',str(P/'evidence/error-account.json')],capture_output=True)
  self.assertTrue(json.loads(v.stdout)['verified'])
 def test_wrong_audit_pin(self):
  z=subprocess.run([sys.executable,'-B',str(P/'error_account.py'),str(P/'evidence/vintage-audit.json'),'0'*64],capture_output=True)
  self.assertEqual((z.returncode,z.stdout),(2,b''))
