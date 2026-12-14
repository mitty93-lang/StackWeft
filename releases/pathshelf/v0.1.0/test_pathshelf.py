from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest

import pathshelf as p

HERE=Path(__file__).resolve().parent
R=HERE/'verified-run'
def cli(*cmd):
    return subprocess.run([sys.executable,'-B',str(HERE/'pathshelf.py'),*map(str,cmd)],cwd=HERE,capture_output=True,text=True,timeout=15)

class ReadingWorkflow(unittest.TestCase):
    def setUp(self):
        self.w=p.read(R/'weights.json'); self.review=p.read(R/'example-result.json'); self.picks=p.read(R/'approval-example.json')

    def test_extracted_default_cli(self):
        r=cli('review',R/'example.json');self.assertEqual(r.returncode,0,r.stderr);self.assertEqual(json.loads(r.stdout),self.review)

    def test_compare_both_complete_profiles(self):
        r=cli('compare',R/'example.json');self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(json.loads(r.stdout),{'pooled':self.review,'recent':p.read(R/'recent-result.json')})

    def test_real_cli_approve_exact_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/'reading.json'
            got=cli('assemble',R/'example-result.json',R/'approval-example.json',out)
            self.assertEqual(got.returncode,0,got.stderr)
            self.assertEqual(p.read(out),p.read(R/'approval-result.json'))
            saved=out.read_bytes()
            self.assertNotEqual(cli('assemble',R/'example-result.json',R/'approval-example.json',out).returncode,0)
            self.assertEqual(saved,out.read_bytes())

    def test_tampered_evidence_does_not_approve(self):
        self.review['recommendations'][0]['source_link_count']+=1
        with self.assertRaisesRegex(ValueError,'does not match'):p.assemble(self.review,self.picks,self.w)

    def test_profile_mismatch_does_not_approve(self):
        with self.assertRaisesRegex(ValueError,'does not match'):
            p.assemble(self.review,self.picks,p.read(R/'recent-weights.json'))

    def test_unreviewed_or_duplicate_choices(self):
        with self.assertRaises(ValueError):p.assemble(self.review,['Unknown__To__The__Ranker'],self.w)
        with self.assertRaises(ValueError):p.assemble(self.review,self.picks[:1]*2,self.w)

    def test_unsupported_origin_abstains(self):
        got=p.propose(self.w,'Unknown__To__The__Ranker')
        self.assertEqual(got['status'],'unsupported_origin'); self.assertEqual(got['recommendations'],[])

    def test_limits_and_title_validation(self):
        for x in [False,0,11,1.5]:
            with self.assertRaises(ValueError):p.propose(self.w,self.review['origin'],x)
        for x in ['','..','\n',' '*7,'x'*256]:
            with self.assertRaises(ValueError):p.title(x)

    def test_output_is_fixed_domain_and_explained(self):
        for x in self.review['recommendations']:
            self.assertTrue(x['url'].startswith('https://ms.wikipedia.org/wiki/'))
            self.assertGreaterEqual(x['source_link_count'],10)
        ans=p.assemble(self.review,self.picks,self.w)
        self.assertFalse(ans['reader_tracking'])
        self.assertEqual(ans['ranker_sha256'],p.sha(p.stable(self.w)))

    def test_report_honors_both_temporal_controls(self):
        e=p.read(R/'evaluation.json')
        self.assertEqual(e['source_sha256'],p.PINS)
        self.assertEqual(e['test']['model']['origins'],297)
        self.assertGreater(e['test']['model']['top5_weighted_hits'],e['test']['january_only']['top5_weighted_hits'])
        self.assertGreater(e['test']['february_only']['top5_weighted_hits'],e['test']['model']['top5_weighted_hits'])

if __name__=='__main__':unittest.main()
