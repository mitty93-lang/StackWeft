import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import registerscout as r
H=Path(__file__).parent;P=H/'verified-run';S=H/'data/public-snapshot.json.gz'
def invoke(*args):return subprocess.run([sys.executable,'-B',str(H/'registerscout.py'),*map(str,args)],capture_output=True)
class SearchTests(unittest.TestCase):
    def test_actual_build_search_and_citation(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'reg.sqlite';q=invoke('build',S,f);self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual(json.loads(q.stdout)['records'],899)
            q=invoke('search',f,'endangered species','--agency','fish-and-wildlife-service','--limit','3','--weights',P/'weights.json')
            self.assertEqual(q.returncode,0,q.stderr);x=json.loads(q.stdout)
            self.assertGreater(len(x['results']),0)
            self.assertTrue(all('fish-and-wildlife-service' in row['agencies'] and r.valid_url(row['url']) for row in x['results']))
    def test_bad_search_and_wrong_filter(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'reg.sqlite';invoke('build',S,f)
            q=invoke('search',f,'the and of');self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
            q=invoke('search',f,'endangered species','--agency','bogus');self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
            q=invoke('search',f,'supercalifragilisticexpialidocious');self.assertEqual(json.loads(q.stdout)['results'],[])
    def test_rebuild_refuses_existing_file(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'already.sqlite';f.write_bytes(b'original')
            q=invoke('build',S,f);self.assertEqual(q.returncode,2);self.assertEqual(f.read_bytes(),b'original')
    def test_model_predict_entrypoint(self):
        q=invoke('predict',P/'weights.json',P/'fixture.json')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
    def test_wrong_index_model_digest(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'reg.sqlite';invoke('build',S,f)
            w=json.loads((P/'weights.json').read_text());w['training_sha256']='0'*64
            p=Path(d)/'wrong.json';p.write_text(json.dumps(w))
            q=invoke('search',f,'energy','--weights',p);self.assertEqual(q.returncode,2);self.assertIn(b'digest differ',q.stderr)
    def test_agency_model_abstains_without_evidence(self):
        w=r.validate(json.loads((P/'weights.json').read_text()))
        self.assertIsNone(r.classify(w,'abcdefghijklm')['suggestion'])
    def test_manifest_malformed_citation_rejected(self):
        for k in ('https://www.federalregister.gov.invalid/documents/a','https://www.federalregister.gov@localhost/documents/a','http://www.federalregister.gov/documents/a'):
            self.assertFalse(r.valid_url(k))
    def test_disjoint_families_and_dates(self):
        a,b,c=r.partitions(r.snapshot(r.load(S)))
        self.assertEqual(tuple(map(len,(a,b,c))),(372,159,141))
        x=[{r.family(t) for t,_ in q} for q in (a,b,c)]
        self.assertFalse(x[0]&x[1] or x[0]&x[2] or x[1]&x[2])
    def test_reproduce_all_artifacts(self):
        with tempfile.TemporaryDirectory() as d:
            t=Path(d)/'run';q=invoke('train',S,t);self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual({p.name:p.read_bytes() for p in t.iterdir()},{p.name:p.read_bytes() for p in P.iterdir()})
