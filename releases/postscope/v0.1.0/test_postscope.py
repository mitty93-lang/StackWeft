import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import postscope as p

HERE=Path(__file__).resolve().parent
R=HERE/'verified-run'
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'postscope.py'),*map(str,args)],cwd=HERE,capture_output=True,text=True,timeout=15)

class CampaignWorkflow(unittest.TestCase):
    def setUp(self):
        self.model=p.read(R/'weights.json');self.plan=p.read(R/'example.json')
        self.review=p.read(R/'example-result.json');self.observed=p.read(R/'example-outcomes.json')

    def test_exact_review_cli(self):
        result=cli('review',R/'example.json'); self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(json.loads(result.stdout),self.review)

    def test_exact_reconciliation_and_immutable_outfile(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/'comparison.json'
            args=('reconcile',R/'example.json',R/'example-result.json',R/'example-outcomes.json',out)
            z=cli(*args);self.assertEqual(z.returncode,0,z.stderr)
            self.assertEqual(p.read(out),p.read(R/'example-reconciliation.json'))
            self.assertEqual(len(p.read(out)['unreported_draft_ids']),2)
            original=out.read_bytes()
            self.assertEqual(cli(*args).returncode,2);self.assertEqual(out.read_bytes(),original)

    def test_independent_observed_error_comparators(self):
        out=p.reconcile(self.plan,self.model,self.review,self.observed)
        predicted=[r['absolute_error'] for r in out['rows'] if r['absolute_error'] is not None]
        simple=[r['historical_median_absolute_error'] for r in out['rows'] if r['absolute_error'] is not None]
        self.assertEqual(len(simple),out['scored_outcomes'])
        self.assertAlmostEqual(sum(predicted)/len(predicted),out['outcome_mae'])
        self.assertAlmostEqual(sum(simple)/len(simple),out['historical_median_outcome_mae'])
        self.assertEqual(sum(self.observed.values()),out['observed_total'])

    def test_tampered_review_rejected(self):
        self.review['rows'][0]['historical_group_rows']+=1
        with self.assertRaisesRegex(ValueError,'no longer matches'):p.reconcile(self.plan,self.model,self.review,self.observed)

    def test_out_of_support_no_estimate_or_baseline(self):
        found=next((f,c) for f in p.TYPES for c in range(1,4) if self.model['groups'].get(f'{f}:{c}',0)<6)
        features=dict(self.plan['drafts'][0]['features'],format=found[0],category=found[1])
        ans=p.review({'drafts':[{'draft_id':'only','features':features}]},self.model)['rows'][0]
        self.assertEqual(ans['status'],'insufficient_group_support');self.assertIsNone(ans['interaction_estimate'])
        self.assertIsNone(ans['historical_median_comparator'])

    def test_reject_post_publication_feature_fields(self):
        self.plan['drafts'][0]['features']['paid']=False
        with self.assertRaisesRegex(ValueError,'exact'):p.review(self.plan,self.model)

    def test_duplicate_names_and_invalid_numbers(self):
        row=self.plan['drafts'][0];self.plan['drafts'].append(row)
        with self.assertRaisesRegex(ValueError,'duplicate'):p.review(self.plan,self.model)
        self.plan['drafts'].pop();row['features']['weekday']=True
        with self.assertRaisesRegex(ValueError,'invalid'):p.review(self.plan,self.model)

    def test_reject_unknown_reported_posts(self):
        with self.assertRaisesRegex(ValueError,'known draft'):p.reconcile(self.plan,self.model,self.review,{'not-listed':12})

    def test_wrong_training_archive_stays_unwritten(self):
        with tempfile.TemporaryDirectory() as d:
            bad=Path(d)/'bad.zip';bad.write_bytes(b'bad')
            dest=Path(d)/'output';x=cli('train',bad,dest)
            self.assertEqual(x.returncode,2);self.assertIn('source SHA-256',x.stderr);self.assertFalse(dest.exists())

    def test_frozen_real_benchmark_and_honest_baseline(self):
        e=p.read(R/'evaluation.json')
        self.assertEqual(e['source_sha256'],p.SOURCE)
        self.assertEqual(e['splits'],{'fit':309,'development':96,'holdout':95})
        self.assertEqual(e['eligible_holdout'],87)
        self.assertLess(e['development_mae'][e['winner']],e['development_mae']['overall'])
        self.assertGreater(e['held_out_mae'][e['winner']],e['held_out_mae']['overall'])

    def test_corrupted_model_vector_rejected(self):
        self.model['effects']['type=Photo']=float('nan')
        with self.assertRaisesRegex(ValueError,'coefficients'):p.review(self.plan,self.model)

if __name__=='__main__':unittest.main()
