import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import galleryroute as g
HERE=Path(__file__).resolve().parent; R=HERE/'verified-run'
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(HERE/'galleryroute.py'),*map(str,args)],cwd=HERE,text=True,capture_output=True,timeout=12)
class GalleryRoute(unittest.TestCase):
    def setUp(self):
        self.w=g.read(R/'weights.json');self.d=g.read(R/'example.json');self.r=g.read(R/'example-result.json');self.p=g.read(R/'example-choices.json')
    def test_exact_review_cli(self):
        a=cli('review',R/'example.json')
        self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(json.loads(a.stdout),self.r)
    def test_exact_export_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';args=('export',R/'example.json',R/'example-result.json',R/'example-choices.json','--out',p)
            a=cli(*args);self.assertEqual(a.returncode,0,a.stderr);self.assertEqual(g.read(p),g.read(R/'example-decisions.json'))
            old=p.read_bytes();self.assertEqual(cli(*args).returncode,2);self.assertEqual(p.read_bytes(),old)
    def test_tampered_review_refused(self):
        self.r['drafts'][0]['known_terms']+=1
        with self.assertRaisesRegex(ValueError,'does not match'):g.export(self.w,self.d,self.r,self.p)
    def test_draft_change_refused(self):
        self.d['drafts'][0]['summary']='changed'
        with self.assertRaisesRegex(ValueError,'does not match'):g.export(self.w,self.d,self.r,self.p)
    def test_known_pinned_manual_destination(self):
        out=g.export(self.w,self.d,self.r,self.p)
        self.assertEqual(len(out['assigned']),2)
        self.assertTrue(all(g.COMMIT in f['source'] for f in out['assigned']))
        self.assertEqual(len(out['unassigned_ids']),2)
    def test_unknown_section_or_draft_refused(self):
        r=next(iter(self.p))
        for a,b in [('not-draft','cluster'),(r,'unrecognized')]:
            with self.assertRaises(ValueError):g.export(self.w,self.d,self.r,{a:b})
    def test_low_vocabulary_abstains(self):
        self.d['drafts'][0].update(title='zzzzzzxxx',summary='qqqqqqhhh')
        r=g.review(self.w,self.d)['drafts'][0]; self.assertEqual(r['status'],'manual_review');self.assertEqual(r['candidates'],[])
    def test_duplicate_and_malformed_ids_refused(self):
        self.d['drafts'].append(self.d['drafts'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):g.review(self.w,self.d)
        self.d['drafts'].pop();self.d['drafts'][0]['id']='../one'
        with self.assertRaisesRegex(ValueError,'invalid'):g.review(self.w,self.d)
    def test_model_invalid_weights_refused(self):
        j=next(iter(self.w['idf']));self.w['idf'][j]=float('nan')
        with self.assertRaisesRegex(ValueError,'weights'):g.review(self.w,self.d)
    def test_frozen_genuine_corpus_metrics(self):
        e=g.read(R/'evaluation.json')
        self.assertEqual(e['source_commit'],g.COMMIT); self.assertEqual(e['source_sha256'],g.PIN)
        self.assertGreater(e['heldout']['prose']['top3'],e['heldout']['majority']['top1'])
    def test_wrong_source_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'bad.zip';p.write_bytes(b'bad');o=Path(d)/'out';a=cli('train',p,o)
            self.assertEqual(a.returncode,2);self.assertIn('SHA-256',a.stderr);self.assertFalse(o.exists())
if __name__=='__main__':unittest.main()
