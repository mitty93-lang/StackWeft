import json,pathlib,subprocess,sys,unittest
import stresslens as s
R=pathlib.Path(__file__).parent;V=R/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w=s.validate(json.loads((V/'weights.json').read_bytes()))
        cls.practice=json.loads((V/'practice.json').read_bytes())
    def cli(self,*a):
        return subprocess.run([sys.executable,str(R/'stresslens.py'),*map(str,a)],timeout=10,capture_output=True,text=True)
    def expected(self,command,fixture,*args):
        p=self.cli(command,*args);self.assertEqual(p.returncode,0,p.stderr)
        self.assertEqual(json.loads(p.stdout),json.loads((V/fixture).read_bytes()))
    def test_rank_real_dictionary_phones(self):
        self.expected('rank','example-result.json',V/'example.json')
    def test_quiz_real_pronunciation_options(self):
        self.expected('quiz','quiz-result.json')
    def test_grade_real_pronunciation_correct(self):
        self.expected('check','check-result.json','banana',2)
    def test_grade_mistake_is_clear(self):
        p=self.cli('check','banana',1);self.assertEqual(p.returncode,0,p.stderr)
        got=json.loads(p.stdout);self.assertFalse(got['correct']);self.assertEqual(got['reference_syllable'],2)
    def test_reject_stress_leak_and_invalid_phones(self):
        ph=json.loads((V/'example.json').read_bytes())['phones'];ph=list(ph)
        ix=next(i for i,k in enumerate(ph) if k in s.VOWELS)
        for v in (ph[ix]+'1','INVALID'):
            bad=ph.copy();bad[ix]=v
            self.assertRaises(ValueError,s.predict,self.w,{'phones':bad})
    def test_absent_word_or_outside_range_fails_closed(self):
        for word,guess in [('?',1),('banana',9)]:
            p=self.cli('check',word,guess);self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
    def test_invalid_scales_rejected(self):
        with self.assertRaises(ValueError):s.validate(dict(self.w,scales=[1]))
    def test_test_receipt_better_than_count_baseline(self):
        e=json.loads((V/'evaluation.json').read_bytes());t=e['heldout']
        self.assertEqual(t['records'],e['splits']['test']['records'])
        self.assertGreater(t['correct'],t['baseline_correct'])
        self.assertGreaterEqual(t['top2'],t['correct'])
    def test_quiz_hides_answer_field(self):
        self.assertTrue(all(set(v)=={'word','vowel_nuclei'} for v in s.course(self.practice)))
if __name__=='__main__':unittest.main()
