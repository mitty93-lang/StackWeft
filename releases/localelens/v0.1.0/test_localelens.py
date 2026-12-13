import json,pathlib,subprocess,sys,unittest
import localelens as m
R=pathlib.Path(__file__).parent; V=R/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=m.validate(json.loads((V/'weights.json').read_bytes()))
        cls.example=(V/'example.csv').read_text()
    def cli(self,*a):
        return subprocess.run([sys.executable,str(R/'localelens.py'),*map(str,a)],timeout=12,capture_output=True,text=True)
    def test_actual_label_cli(self):
        p=self.cli('label',V/'example.json');self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((V/'example-result.json').read_bytes()))
    def test_actual_audit_cli_and_deliberate_mismatch(self):
        p=self.cli('audit',V/'example.csv');self.assertEqual(p.returncode,0,p.stderr)
        got=[json.loads(l) for l in p.stdout.splitlines()]
        self.assertEqual(got,json.loads((V/'example-audit.json').read_bytes()))
        self.assertIn('possible_locale_mismatch',got[-1]['review_reasons'])
    def test_unsupported_declared_locale_not_guessed(self):
        h,first,*_=self.example.splitlines(); a=first.split(',',2); a[1]='de-DE'
        p=m.audit(self.model,h+'\n'+','.join(a)+'\n')
        self.assertEqual(p[0]['review_reasons'],['unsupported_locale'])
        self.assertIsNone(p[0]['suggested_language'])
    def test_too_short_returns_review(self):
        self.assertEqual(m.predict(self.model,'')["review_reasons"],['too_short'])
        self.assertIsNone(m.predict(self.model,'')["suggested_language"])
    def test_repeated_ids_rejected(self):
        row=self.example.strip().splitlines()[-1]+'\n'
        with self.assertRaises(ValueError):m.audit(self.model,self.example+row)
    def test_bad_json_fails_cli_closed(self):
        p=self.cli('label',V/'example.csv');self.assertEqual(p.returncode,2)
        self.assertFalse(p.stdout)
    def test_corrupt_weights_rejected(self):
        with self.assertRaises(ValueError):m.validate(dict(self.model,features={'mismatch':[1,2,3]}))
    def test_no_raw_text_in_audit(self):
        self.assertTrue(all('text' not in x for x in m.audit(self.model,self.example)))
    def test_hashed_and_fixed_holdout(self):
        e=json.loads((V/'evaluation.json').read_bytes())
        self.assertEqual(len(e['source_digests']),9)
        self.assertEqual(e['splits']['test']['rows'],e['raw']['test'])
        self.assertEqual(sum(row[i] for i,row in enumerate(e['raw']['model_confusion'])),e['raw']['model_correct'])
if __name__=='__main__':unittest.main()
