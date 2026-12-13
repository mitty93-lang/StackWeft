import json, pathlib, subprocess, sys, unittest
import syntaxweft as s

ROOT=pathlib.Path(__file__).parent
FIX=ROOT/'verified-run'

class LocalWorkflow(unittest.TestCase):
    def cli(self,*argv):
        return subprocess.run([sys.executable,str(ROOT/'syntaxweft.py'),*map(str,argv)],capture_output=True,text=True,timeout=10)
    def fixture(self):
        return (FIX/'example.conllu').read_bytes()
    def test_audit_real_fixture(self):
        p=self.cli('audit',FIX/'example.conllu')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),{'sentences':1,'word_tokens':8,'issues':[]})
    def test_cycle_is_rejected(self):
        b=self.fixture().decode().splitlines()
        fields=b[0].split('\t')
        fields[6]=fields[0];fields[7]='dep';b[0]='\t'.join(fields)
        a,_=s.audit(('\n'.join(b)+'\n').encode())
        self.assertIn('dependency_cycle',{x['code'] for x in a['issues']})
    def test_missing_head_and_bad_columns(self):
        b=self.fixture().decode().splitlines()
        f=b[0].split('\t'); f[6]='99999'; b[0]='\t'.join(f)
        b[1]=b[1].split('\t',1)[0]
        a,_=s.audit(('\n'.join(b)+'\n').encode())
        self.assertTrue({'missing_head','field_count_or_empty'}<={x['code'] for x in a['issues']})
    def test_boundary_and_crlf(self):
        a,_=s.audit(self.fixture().rstrip().replace(b'\n',b'\r\n'))
        self.assertTrue({'noncanonical_encoding','final_sentence_boundary'}<={x['code'] for x in a['issues']})
    def test_cli_runs_complete_weights(self):
        p=self.cli('tag',FIX/'example.json')
        self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((FIX/'example-result.json').read_bytes()))
    def test_cli_rejects_wrong_file(self):
        p=self.cli('tag',FIX/'example.conllu')
        self.assertEqual(p.returncode,2)
        self.assertFalse(p.stdout)
    def test_weight_schema_rejects_malformed_counts(self):
        model=s.read_model(FIX/'weights.json.gz')
        model['prior']=[0]; self.assertRaises(ValueError,s.validate,model)
    def test_evaluation_counters(self):
        x=json.loads((FIX/'evaluation.json').read_bytes())
        t=x['heldout']['tagger']; b=x['heldout']['word_majority']
        self.assertEqual(t['tokens'],x['splits']['test']['tokens'])
        self.assertEqual(t['correct'],sum(t['confusion_rows_gold'][i][i] for i in range(len(s.TAGS))))
        self.assertGreater(t['correct'],b['correct'])
    def test_bad_requests(self):
        m=s.read_model(FIX/'weights.json.gz')
        for o in ({'tokens':[]},{'tokens':['  ']},{'tokens':['a\0b']},{'tokens':['a']*513}):
            with self.assertRaises(ValueError): s.predict(m,o)
if __name__=='__main__': unittest.main()
