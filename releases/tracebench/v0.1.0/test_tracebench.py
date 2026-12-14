import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import tracebench as t

HERE=Path(__file__).resolve().parent
RUN=HERE/'verified-run'
def cli(*x):
    return subprocess.run([sys.executable,'-B',str(HERE/'tracebench.py'),*map(str,x)],cwd=HERE,text=True,capture_output=True,timeout=20)

class DeskWorkflow(unittest.TestCase):
    def setUp(self):
        self.batch=t.read(RUN/'example.json')
        self.review=t.read(RUN/'example-result.json')
        self.model=t.read(RUN/'weights.json')
        self.actions=t.read(RUN/'example-dispositions.json')

    def test_pinned_cli_review(self):
        r=cli('review',RUN/'example.json')
        self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout),self.review)

    def test_actual_queue_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'queue.json'; args=('queue',RUN/'example.json',RUN/'example-result.json',RUN/'example-dispositions.json',out)
            r=cli(*args);self.assertEqual(r.returncode,0,r.stderr)
            ans=t.read(out)
            self.assertEqual(ans,t.read(RUN/'example-queue.json'))
            self.assertEqual(len(ans['queue']),2);self.assertEqual(len(ans['unrouted_case_ids']),3)
            prev=out.read_bytes();self.assertEqual(cli(*args).returncode,2);self.assertEqual(out.read_bytes(),prev)

    def test_changed_review_does_not_queue(self):
        self.review['rows'][0]['candidate_label']='corrupted'
        with self.assertRaisesRegex(ValueError,'does not match'):t.register(self.batch,self.model,self.review,self.actions)

    def test_changed_trace_does_not_queue(self):
        self.batch['cases'][0]['samples'][0][0]+=1
        with self.assertRaisesRegex(ValueError,'does not match'):t.register(self.batch,self.model,self.review,self.actions)

    def test_unknown_case_or_action_fails(self):
        with self.assertRaisesRegex(ValueError,'captured'):t.register(self.batch,self.model,self.review,{'not-there':'defer'})
        with self.assertRaisesRegex(ValueError,'disposition'):t.register(self.batch,self.model,self.review,{next(iter(self.actions)):'unsupported'})

    def test_malformed_or_repeated_case_fails(self):
        self.batch['cases'].append(self.batch['cases'][0])
        with self.assertRaisesRegex(ValueError,'repeated'):t.triage(self.batch,self.model)
        self.batch['cases'].pop();self.batch['cases'][0]['samples'][0][0]=True
        with self.assertRaisesRegex(ValueError,'integer'):t.triage(self.batch,self.model)

    def test_unsupported_phase_is_rejected(self):
        self.batch['cases'][0]['phase']='unknown'
        with self.assertRaisesRegex(ValueError,'phase'):t.triage(self.batch,self.model)

    def test_outside_fit_abstains(self):
        self.batch['cases'][0]['samples']=[[99_999]*6 for _ in range(15)]
        result=t.triage(self.batch,self.model)['rows'][0]
        self.assertEqual(result['status'],'unclassified_review_required')
        self.assertIsNone(result['candidate_label'])

    def test_corrupted_model_is_rejected(self):
        self.model['stages']['lp1']['scale'][2]=0
        with self.assertRaisesRegex(ValueError,'nonpositive'):t.triage(self.batch,self.model)

    def test_bench_fixed_split_and_real_baselines(self):
        ev=t.read(RUN/'evaluation.json')
        self.assertEqual(ev['source_sha256'],t.SOURCE)
        self.assertEqual(ev['splits'],{'train':262,'dev':86,'test':109})
        self.assertEqual(ev['test']['selected']['correct'],80)
        self.assertEqual(ev['test']['last_sample_centroid']['correct'],54)
        self.assertEqual(ev['test']['majority']['correct'],46)
        self.assertEqual(ev['test']['routed'],{'total':50,'correct':47})

    def test_wrong_training_zip_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'bad.zip';out=Path(d)/'out';inp.write_text('not the pinned archive')
            r=cli('train',inp,out);self.assertEqual(r.returncode,2);self.assertIn('SHA-256',r.stderr)
            self.assertFalse(out.exists())

if __name__=='__main__': unittest.main()
