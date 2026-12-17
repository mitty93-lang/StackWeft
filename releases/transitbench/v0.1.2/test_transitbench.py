import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import transitbench as t
HERE=Path(__file__).resolve().parent;R=HERE/'verified-run'
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'transitbench.py'),*map(str,args)],cwd=HERE,text=True,capture_output=True,timeout=15)
class TestArchiveReview(unittest.TestCase):
    def setUp(self):
        self.m=t.read(R/'weights.json');self.b=t.read(R/'example.json')
        self.r=t.read(R/'example-result.json');self.labels=t.read(R/'example-labels.json')
    def test_exact_public_review(self):
        a=cli('review',R/'example.json');self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(json.loads(a.stdout),self.r)
    def test_audit_cli_receipt_immutable(self):
        with tempfile.TemporaryDirectory() as d:
            o=Path(d)/'audit.json';args=('audit',R/'example.json',R/'example-result.json',R/'example-labels.json','--out',o)
            a=cli(*args);self.assertEqual(a.returncode,0,a.stderr);b=o.read_bytes()
            self.assertEqual(t.read(o),t.read(R/'example-audit.json'));self.assertEqual(cli(*args).returncode,2);self.assertEqual(o.read_bytes(),b)
    def test_tampered_review_and_unknown_id_block(self):
        self.r['objects'][0]['archive_model_status']='changed'
        with self.assertRaisesRegex(ValueError,'does not match'):t.audit(self.m,self.b,self.r,self.labels)
        with self.assertRaisesRegex(ValueError,'known reviewed'):t.audit(self.m,self.b,t.review(self.m,self.b),{'K09920.01':'CANDIDATE'})
    def test_input_feature_strict_no_disposition_feature(self):
        self.b['objects'][0]['koi_pdisposition']='CANDIDATE'
        with self.assertRaisesRegex(ValueError,'unexpected transit fields'):t.review(self.m,self.b)
    def test_incomplete_fit_and_support_abstain(self):
        d=self.b['objects'][0];d['koi_period']=None
        self.assertEqual(t.review(self.m,self.b)['objects'][0]['archive_model_status'],'incomplete_fit')
        d['koi_period']=1e11
        row=t.review(self.m,self.b)['objects'][0];self.assertEqual(row['archive_model_status'],'outside_fit_support')
        self.assertIsNone(row['archive_model_score']);self.assertIsNone(row['snr_baseline'])
    def test_nonfinite_and_boolean_are_invalid(self):
        for v in (True,float('nan')):
            d=dict(self.b['objects'][0],koi_period=v)
            self.assertEqual(t.eligible(d),'invalid_numeric')
    def test_duplicate_targets_rejected(self):
        self.b['objects'].append(self.b['objects'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):t.review(self.m,self.b)
    def test_same_host_never_moves_between_split(self):
        ids=(757450,892772,1234746,9715851)
        self.assertEqual([t.fold(i) for i in ids],[t.fold(int(str(i))) for i in ids])
    def test_frozen_archive_results(self):
        e=t.read(R/'evaluation.json')
        self.assertEqual(e['source_sha256'],t.PIN);self.assertEqual(e['input']['rows_read'],8054)
        self.assertGreater(e['holdout']['model']['balanced_accuracy'],.5)
        self.assertEqual(e['holdout']['model']['rows'],e['holdout']['snr_only']['rows'])
    def test_reject_corrupt_fitted_coefficient(self):
        self.m['scales'][0]=0
        with self.assertRaisesRegex(ValueError,'scale'):t.review(self.m,self.b)
    def test_wrong_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            inp=Path(d)/'wrong.csv';inp.write_text('not upstream');out=Path(d)/'out'
            a=cli('train',inp,out);self.assertEqual(a.returncode,2);self.assertIn('source digest',a.stderr);self.assertFalse(out.exists())
if __name__=='__main__':unittest.main()
