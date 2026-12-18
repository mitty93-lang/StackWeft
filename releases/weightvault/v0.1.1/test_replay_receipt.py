import json,hashlib,subprocess,sys,unittest,itertools
from pathlib import Path
import replay_receipt as r
P=Path(__file__).resolve().parent;D=P/'verified-run'
class Replay(unittest.TestCase):
 def call(self,pin=None):
  return [sys.executable,'-B',str(P/'replay_receipt.py'),str(D),str(D/'example.json'),pin or r.H((D/'manifest.json').read_bytes()),r.H((D/'example.json').read_bytes())]
 def test_exact_native_roundtrip(self):
  a=subprocess.check_output(self.call());self.assertEqual(a,(D/'example-replay-receipt.json').read_bytes())
  q=subprocess.check_output(self.call()+['--verify',str(D/'example-replay-receipt.json')]);self.assertTrue(json.loads(q)['verified'])
 def test_bad_checkpoint_pin(self):
  a=subprocess.run(self.call('0'*64),capture_output=True);self.assertEqual((a.returncode,a.stdout),(2,b''))
 def test_exhaustive_input_grid(self):
  d=[dict(type=k,hour=h,weekend=j) for k,h,j in itertools.product(('link','photo','status','video'),range(24),(False,True))]
  b=json.dumps(d).encode();out=r.replay(D,b,r.H((D/'manifest.json').read_bytes()),r.H(b))
  self.assertEqual((out['rows'],out['route_counts']),(192,{'intentional_global_mode':192}))
