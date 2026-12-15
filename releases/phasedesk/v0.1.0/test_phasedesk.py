import pathlib,subprocess,sys,tempfile,unittest
from phasedesk import read,enc
H=pathlib.Path(__file__).parent;O=H/'out'
def cli(*a):return subprocess.run([sys.executable,'-B',str(H/'phasedesk.py'),*map(str,a)],capture_output=True,timeout=20)
class Cases(unittest.TestCase):
 def test_complete_and_conflict(self):
  a=['finalize',O/'example.json',O/'plan.json',O/'votes-a.json',O/'votes-b.json']
  c=cli(*a);self.assertEqual(c.returncode,3);self.assertEqual(c.stdout,(O/'blocked-result.json').read_bytes())
  c=cli(*a,'--adjudication',O/'votes-adjudication.json')
  self.assertEqual(c.returncode,0,c.stderr);self.assertEqual(c.stdout,(O/'accepted-result.json').read_bytes())
 def test_blind(self):
  r=cli('packet',O/'example.json',O/'plan.json','reviewer-a')
  self.assertEqual(r.stdout,(O/'packet-a.json').read_bytes());self.assertNotIn(b'labels',r.stdout)
  self.assertEqual(cli('packet',O/'example.json',O/'plan.json','adjudicator').returncode,2)
 def test_bad_role_and_mismatched_vote(self):
  self.assertEqual(cli('plan',O/'example.json','r','r','chair').returncode,2)
  self.assertEqual(cli('finalize',O/'example.json',O/'plan.json',O/'votes-b.json',O/'votes-a.json').returncode,2)
 def test_malformed_input(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'bad.json';p.write_bytes(enc([{'id':'x','features':[0]}]))
   self.assertEqual(cli('plan',p,'a','b','q').returncode,2)
 def test_portable_suggestions_replay(self):
  c=cli('suggest',O/'example.json',O/'weights.json');self.assertEqual(c.returncode,0,c.stderr)
  self.assertEqual(c.stdout,(O/'fixture-result.json').read_bytes())
 def test_heldout_participant_and_both_story_slices(self):
  t=read(O/'evaluation.json')
  self.assertEqual((t['fit_participant_count'],t['heldout_participant_count'],t['heldout_clip_count']),(2,1,2))
  self.assertEqual(set(t['slices']),{'all','heldout-clip-1','heldout-clip-2'})
  for s in t['slices'].values():self.assertGreater(s['model']['macro_f1'],s['majority']['macro_f1'])
 def test_replay_identical_and_wrong_packet_binding_rejected(self):
  q=['packet',O/'example.json',O/'plan.json','reviewer-b']
  a,b=cli(*q),cli(*q)
  self.assertEqual(a.returncode,0);self.assertEqual(a.stdout,b.stdout)
  self.assertNotIn(b'labels',a.stdout);self.assertNotIn(b'suggestions',a.stdout)
  with tempfile.TemporaryDirectory() as t:
   f=pathlib.Path(t)/'bad.json';d=read(O/'example.json')
   d[0]['features'][0]+=0.01;f.write_bytes(enc(d))
   self.assertEqual(cli('packet',f,O/'plan.json','reviewer-b').returncode,2)
 def test_conflict_cannot_be_overruled_outside_disagreement(self):
  with tempfile.TemporaryDirectory() as t:
   f=pathlib.Path(t)/'bad.json';d=read(O/'votes-adjudication.json')
   k=next(k for k in read(O/'votes-a.json')['labels'] if k not in d['labels'])
   d['labels'][k]='P';f.write_bytes(enc(d))
   self.assertEqual(cli('finalize',O/'example.json',O/'plan.json',O/'votes-a.json',O/'votes-b.json','--adjudication',f).returncode,2)
