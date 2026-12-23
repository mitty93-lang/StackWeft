import unittest,json,hashlib,subprocess,sys,itertools
from fractions import Fraction as F
from pathlib import Path
P=Path(__file__).resolve().parent
class Sensitivity(unittest.TestCase):
 def test_exact_79_cases(self):
    raw=(P/'evidence/vintage-audit.json').read_bytes();pin=hashlib.sha256(raw).hexdigest()
    args=[sys.executable,'-B',str(P/'month_sensitivity.py'),str(P/'evidence/vintage-audit.json'),pin]
    run=subprocess.run(args,capture_output=True);self.assertEqual(run.returncode,0,run.stderr);self.assertEqual(run.stdout,(P/'evidence/month-sensitivity.json').read_bytes())
    result=json.loads(run.stdout);obs=json.loads(raw)['later']['rows'];n=0
    for group in result['cases']:
        ref={}
        for keep in itertools.combinations(obs,12-group['omission_count']):
            ks={r['month'] for r in keep}
            om=tuple(r['month'] for r in obs if r['month'] not in ks)
            p=sum(abs(F(str(r['observed_f']))-F(str(r['reference_f']['pooled']))) for r in keep)
            l=sum(abs(F(str(r['observed_f']))-F(str(r['reference_f']['linear40']))) for r in keep)
            ref[om]=(p-l,'linear40' if p>l else 'pooled' if p<l else 'tie')
        got={tuple(r['omitted']):(F(r['difference_f']),r['lower_error']) for r in group['cases']}
        self.assertEqual(got,ref);n+=len(got)
    self.assertEqual(n,79)
    check=subprocess.run(args+['--verify',str(P/'evidence/month-sensitivity.json')],capture_output=True);self.assertTrue(json.loads(check.stdout)['verified'])
    print('Independent exact retained-month subsets:',n)
 def test_wrong_pin(self):
    z=subprocess.run([sys.executable,'-B',str(P/'month_sensitivity.py'),str(P/'evidence/vintage-audit.json'),'0'*64],capture_output=True);self.assertEqual((z.returncode,z.stdout),(2,b''))
