import json,subprocess,sys,tempfile,unittest
from pathlib import Path
from benchmark import features,model_check,doctor
H=Path(__file__).parent;O=H/'out'
class Proof(unittest.TestCase):
 def test_pinned_cohort_replay(self):
    p=subprocess.run([sys.executable,'-B',str(H/'verify.py')],capture_output=True,check=True,timeout=10)
    self.assertEqual(p.stdout,(O/'centroid-result.json').read_bytes())
    self.assertTrue(all(x['rows']>=100 for x in json.loads(p.stdout)['cohorts']))
 def test_heldout_evidence_preserves_worse_subgroup(self):
    r=json.loads((O/'evaluation.json').read_bytes());s=r['heldout']
    self.assertEqual(sum(r['partitions'].values()),30_000);self.assertEqual(s['all']['rows'],5955)
    self.assertTrue(r['brier_gate']['pass'])
    self.assertGreater(r['paired_brier_improvement']['bootstrap_95_percent'][0],0)
    self.assertGreater(s['recent-delay']['model']['brier'],s['recent-delay']['latest-delay-only']['brier'])
 def test_portable_validation_rejects_degenerate_model(self):
    w=json.loads((O/'weights.json').read_bytes());m=w['candidate'];m['scales'][0]=0
    with self.assertRaises(ValueError):model_check(m)
 def test_scope_does_not_accept_tiny_individual_fixture(self):
    w=json.loads((O/'weights.json').read_bytes());f=json.loads((O/'centroids.json').read_bytes());f[0]['rows']=1
    with self.assertRaises(ValueError):doctor(w,f)
 def test_replay_refuses_unapproved_workbook(self):
    with tempfile.TemporaryDirectory() as d:
       a=Path(d)/'bad.zip';a.write_bytes(b'wrong archive')
       p=subprocess.run([sys.executable,'-B',str(H/'benchmark.py'),'replay',str(a),str(O/'weights.json')],capture_output=True,timeout=10)
       self.assertEqual(p.returncode,2);self.assertIn(b'SHA-256 mismatch',p.stderr)
