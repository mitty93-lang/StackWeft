import json,subprocess,sys,tempfile,unittest,wave
from pathlib import Path
P=Path(__file__).parent;D=P/'verified-run'
def run(*a):return subprocess.run([sys.executable,'-B',str(P/'chordbench.py'),*map(str,a)],capture_output=True)
class T(unittest.TestCase):
 def test_exact_model(self):
  q=run('predict',D/'weights.json',D/'fixture.json');self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(D/'fixture-result.json').read_bytes())
 def test_real_audio_and_no_overwrite(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'triad.wav';q=run('audition','F#m',p);self.assertEqual(q.returncode,0,q.stderr)
   with wave.open(str(p)) as w:self.assertEqual((w.getnframes(),w.getframerate()),(16000,16000));self.assertGreater(len(set(w.readframes(16000))),20)
   b=p.read_bytes();self.assertEqual(run('audition','C',p).returncode,2);self.assertEqual(b,p.read_bytes())
 def test_bad_chord(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'no.wav';q=run('audition','C7;no',p);self.assertEqual(q.returncode,2);self.assertFalse(p.exists())
 def test_unknown_abstains(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/'unseen.json';p.write_text('{"previous":"not_in_corpus"}')
   self.assertEqual(json.loads(run('predict',D/'weights.json',p).stdout)['suggestions'],[])
 def test_wrong_source(self):
  self.assertEqual(run('train',D/'fixture.json','absent').returncode,2)
 def test_benchmark(self):
  e=json.loads((D/'evaluation.json').read_bytes());self.assertEqual((e['top1'],e['top5'],e['heldout_changes']),(79,170,272))
