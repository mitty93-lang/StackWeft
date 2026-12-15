import json,subprocess,sys,tempfile,unittest
from pathlib import Path
import rightspin as r
H=Path(__file__).parent
D=H/'data';P=H/'verified-run'
def inv(*x):return subprocess.run([sys.executable,'-B',str(H/'rightspin.py'),*map(str,x)],capture_output=True)
def cmd(n):return json.loads((P/(n+'.json')).read_bytes())
def doc(rights):return r.encode({'data':[{'attributes':{'doi':'10.1234/contract-qa','rightsList':rights}}]})
class Tests(unittest.TestCase):
    def test_actual_good_batch(self):
        q=inv('audit',D/'good.json','--gate')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(D/'good-result.json').read_bytes())
    def test_actual_mixed_batch_rejected(self):
        q=inv('audit',D/'review.json','--gate')
        self.assertEqual(q.returncode,1,q.stderr);self.assertEqual(q.stdout,(D/'review-result.json').read_bytes())
    def test_actual_allowlist_gates(self):
        raw=json.loads((D/'good-result.json').read_bytes()); license=raw['records'][0]['declarations'][0]['normalized'][0]
        q=inv('audit',D/'good.json','--gate','--allow',license);self.assertEqual(q.returncode,0,q.stderr)
        other='MIT' if license!='MIT' else 'ISC'
        q=inv('audit',D/'good.json','--gate','--allow',other);self.assertEqual(q.returncode,1,q.stderr)
    def test_source_pin(self):
        q=inv('audit',D/'good.json','--pin','0'*64,'--gate')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_conflicting_identifiers(self):
        q=r.audit(doc([{'rightsIdentifier':'cc-by-4.0','rightsUri':'https://creativecommons.org/licenses/by-nc/4.0/'}]))
        self.assertEqual(q['counts'],{'conflict':1})
    def test_multiple_and_untrusted_host(self):
        q=r.audit(doc([{'rightsIdentifier':'MIT'},{'rightsIdentifier':'ISC'}]))
        self.assertEqual(q['counts'],{'multiple':1})
        q=r.audit(doc([{'rightsUri':'https://creativecommons.org.invalid/licenses/by/4.0'}]))
        self.assertEqual(q['counts'],{'unrecognized':1})
    def test_duplicate_doi_and_duplicate_key(self):
        d={'attributes':{'doi':'10.1234/contract-qa'}}
        with self.assertRaisesRegex(ValueError,'duplicate DOI'):r.audit(r.encode({'data':[d,d]}))
        with self.assertRaisesRegex(ValueError,'duplicate JSON field'):r.parse(b'{"data":[],"data":[]}')
    def test_model_cli_and_noncount_guard(self):
        q=inv('predict',P/'weights.json',P/'fixture.json')
        self.assertEqual(q.returncode,0,q.stderr);self.assertEqual(q.stdout,(P/'fixture-result.json').read_bytes())
        q=inv('predict',P/'weights.json',P/'fixture-result.json')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_exact_training_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            tgt=Path(tmp)/'train';q=inv('train',D/'snapshot.json.gz',tgt)
            self.assertEqual(q.returncode,0,q.stderr)
            for f in tgt.iterdir():self.assertEqual(f.read_bytes(),(P/f.name).read_bytes())
        e=cmd('evaluation');self.assertEqual((e['train_rows'],e['heldout_rows'],e['train_groups'],e['heldout_groups']),(480,160,12,4))
        self.assertLess(e['correct'],e['majority_correct'])
    def test_declarations_never_used_as_features(self):
        a={'publicationYear':2025,'rightsList':[{'rightsIdentifier':'CC0-1.0'}]}
        self.assertEqual(r.features(a),r.features({'publicationYear':2025}))
