import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import queueweave as q
HERE=Path(__file__).resolve().parent;R=HERE/'verified-run'
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'queueweave.py'),*map(str,args)],cwd=HERE,text=True,capture_output=True,timeout=15)
class TestQueueWeave(unittest.TestCase):
    def setUp(self):
        self.w=q.read(R/'weights.json');self.b=q.read(R/'example.json')
        self.r=q.read(R/'example-result.json');self.p=q.read(R/'example-choices.json')
    def test_exact_public_review_cli(self):
        x=cli('review',R/'example.json')
        self.assertEqual(x.returncode,0,x.stderr);self.assertEqual(json.loads(x.stdout),self.r)
    def test_actual_assignment_and_non_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            o=Path(d)/'assign.json';args=('assign',R/'example.json',R/'example-result.json',R/'example-choices.json','--out',o)
            x=cli(*args);self.assertEqual(x.returncode,0,x.stderr);b=o.read_bytes()
            self.assertEqual(q.read(o),q.read(R/'example-assignment.json'))
            self.assertEqual(cli(*args).returncode,2);self.assertEqual(o.read_bytes(),b)
    def test_sensitive_pattern_stays_local_and_unassigned(self):
        b={'tickets':[{'id':'x','text':'sample@example.invalid'}]}
        out=q.review(self.w,b);self.assertEqual(out['tickets'][0]['status'],'remove_sensitive_patterns')
        self.assertNotIn('sample@',q.pack(out).decode())
        with self.assertRaisesRegex(ValueError,'sensitive patterns'):q.assign(self.w,b,out,{'x':q.INTENTS[0]})
    def test_text_taxonomy_keyword_does_not_echo_input(self):
        b={'tickets':[{'id':'x','text':q.INTENTS[0].replace('_',' ')}]}
        out=q.review(self.w,b);self.assertEqual(out['tickets'][0]['id'],'x');self.assertNotIn('text',out['tickets'][0])
    def test_bad_sketch_and_queue_denied(self):
        self.b['tickets'][0]['features']['word']=[False]
        with self.assertRaisesRegex(ValueError,'numeric sketch'):q.review(self.w,self.b)
        b=q.read(R/'example.json')
        with self.assertRaisesRegex(ValueError,'unsupported'):q.assign(self.w,b,self.r,{next(iter(self.p)):'bad_queue'})
    def test_duplicate_id_denied(self):
        self.b['tickets'].append(self.b['tickets'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):q.review(self.w,self.b)
    def test_tampered_review_is_not_authority(self):
        self.r['tickets'][0]['margin']=None
        with self.assertRaisesRegex(ValueError,'does not match'):q.assign(self.w,self.b,self.r,self.p)
    def test_exact_closed_queue_choice(self):
        o=q.assign(self.w,self.b,self.r,self.p)
        self.assertEqual(len(o['assigned']),2);self.assertEqual(len(o['unassigned_ids']),2)
    def test_sparse_input_abstains(self):
        b={'tickets':[{'id':'only','features':{'word':[],'expanded':[]}}]}
        g=q.review(self.w,b)['tickets'][0];self.assertEqual(g['status'],'manual_review');self.assertFalse(g['queues'])
    def test_model_and_official_split_evidence(self):
        e=q.read(R/'evaluation.json')
        self.assertEqual(e['source_sha256'],q.SOURCE);self.assertEqual(len(e['queues']),16)
        self.assertGreater(e['test']['selected']['top1'],e['test']['majority']['top1'])
        self.assertEqual(e['test']['selected']['count'],e['cohorts']['test'])
    def test_unpinned_input_fails_closed(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'train.csv').write_bytes(b'bad');o=p/'out'
            a=cli('train',p,o);self.assertEqual(a.returncode,2);self.assertIn('SHA-256',a.stderr);self.assertFalse(o.exists())
if __name__=='__main__':unittest.main()
