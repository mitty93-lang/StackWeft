import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import chorustune as c
P=Path(__file__).resolve().parent
R=P/'verified-run'; W=c.read(R/'weights.json'); B=c.read(R/'base-weights.json')
Q=c.read(R/'qualification-example.json'); C=c.read(R/'calibration.json')
def cli(*a):return subprocess.run([sys.executable,'-B',str(P/'chorustune.py'),*map(str,a)],capture_output=True)
class Tests(unittest.TestCase):
    def test_summarize_real_recording(self):
        q=cli('summarize',P/'real-recording-example.json')
        self.assertEqual(q.stdout,(R/'example.json').read_bytes())
    def test_real_inference(self):
        q=cli('predict',R/'weights.json',R/'example.json')
        self.assertEqual(q.stdout,(R/'example-result.json').read_bytes())
    def test_adapt_exact_and_no_clobber(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'candidate.json'
            self.assertEqual(cli('adapt',R/'base-weights.json',R/'calibration.json',p,'--blend',1).returncode,0)
            self.assertEqual(p.read_bytes(),(R/'weights.json').read_bytes())
            self.assertEqual(cli('adapt',R/'base-weights.json',R/'calibration.json',p,'--blend',1).returncode,2)
    def test_real_promotion_decision(self):
        q=cli('qualify',R/'base-weights.json',R/'weights.json',R/'qualification-example.json')
        self.assertEqual(q.stdout,(R/'qualification-result.json').read_bytes())
        self.assertEqual(json.loads(q.stdout)['recommended'],'retain_base')
    def test_overlap_rejected(self):
        with self.assertRaisesRegex(ValueError,'overlaps'):c.qualify(B,W,Q+C)
    def test_unrelated_base_rejected(self):
        w=copy.deepcopy(W);w['base'][c.LABELS[0]][0]=.123
        with self.assertRaisesRegex(ValueError,'same base'):c.qualify(B,w,Q)
    def test_requires_all_families(self):
        with self.assertRaisesRegex(ValueError,'every family'):c.qualify(B,W,[r for r in Q if r['label']!=c.LABELS[0]])
    def test_bad_feature(self):
        with self.assertRaises(ValueError):c.recording([[2]*22]*2)
    def test_source_pin(self):
        with self.assertRaisesRegex(ValueError,'checksum'):c.archive(R/'weights.json')
    def test_partition_disjointness(self):
        t=c.read(R/'evaluation.json')['split_ids']
        self.assertEqual(len(set(sum(t.values(),[]))),sum(len(v) for v in t.values()))
        self.assertEqual(sum(len(v) for v in t.values()),59)
