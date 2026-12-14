import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import strokeatlas as s
HERE=Path(__file__).resolve().parent
R=HERE/'verified-run'
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'strokeatlas.py'),*map(str,args)],cwd=HERE,capture_output=True,text=True,timeout=15)
class TestReview(unittest.TestCase):
    def setUp(self):
        self.w=s.read(R/'weights.json');self.b=s.read(R/'example.json');self.exp=s.read(R/'example-result.json')
    def test_review_cli(self):
        r=cli('review',R/'example.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout),self.exp)
    def test_report_cli_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            tmp=Path(d)/'report.html';cmd=('report',R/'example.json','--output',tmp)
            a=cli(*cmd);self.assertEqual(a.returncode,0,a.stderr);b=tmp.read_bytes()
            self.assertEqual(b,(R/'example-report.html').read_bytes());self.assertEqual(cli(*cmd).returncode,2);self.assertEqual(tmp.read_bytes(),b)
    def test_report_has_text_path_description_and_no_network(self):
        r=s.report(self.w,self.b).decode()
        self.assertIn('<html lang="en">',r);self.assertIn('aria-label=',r)
        for word in ('Start','End','Total path length','Circle: start','Square: end'):self.assertIn(word,r)
        for word in ('<script','http://','https://','<img'):self.assertNotIn(word,r)
    def test_hash_binds_paths(self):
        h=s.review(self.w,self.b)
        self.assertEqual(h['batch_sha256'],s.sha(self.b))
        self.b['paths'][0]['points'][0][0]=0.002
        self.assertNotEqual(s.review(self.w,self.b)['rows'][0]['path_sha256'],h['rows'][0]['path_sha256'])
    def test_path_length_check(self):
        self.b['paths'][0]['points'].pop()
        with self.assertRaisesRegex(ValueError,'45 ordered'):s.review(self.w,self.b)
    def test_malformed_and_nonfinite_coordinates(self):
        for v in (True,float('nan'),-1):
            self.b['paths'][0]['points'][0][0]=v
            with self.assertRaisesRegex(ValueError,'finite numbers'):s.review(self.w,self.b)
    def test_repeated_case_and_unsafe_identifier(self):
        self.b['paths'].append(self.b['paths'][0])
        with self.assertRaisesRegex(ValueError,'repeated ID'):s.review(self.w,self.b)
        self.b['paths'].pop();self.b['paths'][0]['id']='<script>'
        with self.assertRaisesRegex(ValueError,'invalid'):s.review(self.w,self.b)
    def test_stationary_paths_abstain(self):
        self.b['paths'][0]['points']=[[.5,.5] for _ in range(45)]
        a=s.review(self.w,self.b)['rows'][0]
        self.assertEqual(a['candidate_classes'],[]);self.assertEqual(a['status'],'unclassified')
    def test_corrupt_template_width(self):
        self.w['templates']['1'][0].pop()
        with self.assertRaisesRegex(ValueError,'malformed template vector'):s.review(self.w,self.b)
    def test_frozen_benchmark_real_and_disjoint(self):
        e=s.read(R/'evaluation.json');self.assertEqual(e['source_sha256'],s.SOURCE)
        self.assertEqual(sum(e['cohorts'].values())+e['duplicates']+e['conflicts'],360)
        self.assertGreater(e['test']['selected']['top3'],e['test']['majority']['top1'])
    def test_source_hash_required(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'wrong.zip';inp.write_bytes(b'not upstream');out=Path(d)/'out'
            a=cli('train',inp,out);self.assertEqual(a.returncode,2);self.assertIn('SHA-256',a.stderr);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
