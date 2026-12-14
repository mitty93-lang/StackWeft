import copy,json,subprocess,sys,tempfile,unittest,zipfile
from pathlib import Path
import lexbridge as l
P=Path(__file__).resolve().parent; R=P/'verified-run'
W=l.read(R/'weights.json');M=l.read(R/'memory.json');X=l.read(R/'example.json')
def cli(*args):
    return subprocess.run([sys.executable,'-B',str(P/'lexbridge.py'),*map(str,args)],capture_output=True)
class Tests(unittest.TestCase):
    def test_review_cli_exact(self):
        result=cli('review',R/'example.json')
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout,(R/'example-result.json').read_bytes())
    def test_export_verified_real_pair(self):
        a=l.read(R/'approval-example.json')
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'new.ftl'
            q=cli('export',R/'example.json',R/'approval-example.json',f)
            self.assertEqual(q.returncode,0,q.stderr)
            self.assertEqual(l.parse(f.read_text()),{x['key']:x['translation'] for x in a})
            self.assertEqual(cli('export',R/'example.json',R/'approval-example.json',f).returncode,2)
    def test_original_source_extract(self):
        q=l.read(R/'example-origin.json')
        with zipfile.ZipFile(P/'firefox-string-sources.zip') as z:
            b=z.read('en/'+q['path'])
        with tempfile.TemporaryDirectory() as t:
            f=Path(t)/'source.ftl';f.write_bytes(b)
            a=cli('extract',f)
            self.assertEqual(a.returncode,0,a.stderr)
            self.assertEqual(json.loads(a.stdout)[q['key']],q['en'])
    def test_markup_selects_and_patterns_omitted(self):
        self.assertEqual(l.parse('foo = { $name }\nbar = Plain\n    extended\nbaz = <a>link</a>\nsafe = Label'),{'safe':'Label'})
    def test_variable_reject(self):
        with self.assertRaisesRegex(ValueError,'manual'):l.audit(W,{'x':'Hello { $person }'},M)
    def test_stale_reject(self):
        d=l.read(R/'approval-example.json');d[0]['source']+=' changed'
        with self.assertRaisesRegex(ValueError,'stale'):l.export(X,d)
    def test_explicit_approval_required(self):
        d=l.read(R/'approval-example.json');d[0]['approved']=False
        with self.assertRaisesRegex(ValueError,'explicitly'):l.export(X,d)
    def test_memory_digest(self):
        with self.assertRaisesRegex(ValueError,'checksum'):l.audit(W,X,M[:-1])
    def test_mismatched_partitions(self):
        with zipfile.ZipFile(P/'firefox-string-sources.zip') as z:
            m=json.loads(z.read('SOURCE-MANIFEST.json'))
        r=[x for labels in m['groups'].values() for x in labels]
        self.assertEqual(len(r),len(set(r)))
    def test_valid_export_with_attribute(self):
        message={'button.label':'Archive','button':'Main'}
        d=[{'key':k,'source':v,'translation':v,'approved':True} for k,v in message.items()]
        self.assertEqual(l.parse(l.export(message,d)),message)
    def test_frozen_review_tradeoff(self):
        r=l.read(R/'evaluation.json')['heldout']
        self.assertEqual(r['selected']['rows'],945)
        self.assertEqual(r['selected']['rows_with_suggestion'],355)
        self.assertEqual(r['selected']['top3_reference'],223)
        self.assertEqual(r['token_jaccard']['top3_reference'],225)
