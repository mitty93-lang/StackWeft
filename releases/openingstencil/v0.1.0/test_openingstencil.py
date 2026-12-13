import json,pathlib,subprocess,sys,unittest
import openingstencil as s
R=pathlib.Path(__file__).parent;V=R/'verified-run'
class Qualification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=s.validate(json.loads((V/'weights.json').read_bytes()))
        cls.p=json.loads((V/'practice.json').read_bytes())
    def cli(self,*args):
        return subprocess.run([sys.executable,str(R/'openingstencil.py'),*map(str,args)],capture_output=True,text=True,timeout=15)
    def compare(self,path,*argv):
        q=self.cli(*argv);self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads(q.stdout),json.loads((V/path).read_bytes()))
    def test_rank_actual_cli(self):
        self.compare('example-result.json','rank',V/'example.json')
    def test_quiz_actual_cli(self):
        self.compare('quiz-result.json','quiz')
    def test_check_actual_game_move(self):
        p=self.p['items'][0];self.compare('check-result.json','check',p['id'],p['observed'])
    def test_strict_request_types(self):
        for inp in ({'moves':['not-SAN']},{'moves':['e4']*8},{'moves':['e4'],'limit':True}):
            with self.assertRaises(ValueError):s.rank(self.m,inp)
    def test_unrecorded_prefix_does_not_invent_moves(self):
        prefix=['a3','a6','h3','h6','b3']
        if s.key(prefix) not in self.m['full']:
            self.assertEqual(s.rank(self.m,{'moves':prefix})['status'],'not_enough_observations')
        self.assertEqual(s.rank(dict(self.m,full={}),{'moves':['e4']})['moves'],[])
    def test_baseline_respects_observed_prefix(self):
        moves=self.p['items'][0]['moves'];a=self.m['full'][s.key(moves)]
        r=s.rank(self.m,{'moves':moves,'baseline':True})
        self.assertEqual(r['method'],'suffix_popularity')
        self.assertTrue(all(k['san'] in a for k in r['moves']))
    def test_quiz_hides_reference_outcome(self):
        self.assertTrue(all('observed' not in x for x in s.quiz(self.p)))
    def test_invalid_input_cli_fails_closed(self):
        p=self.cli('rank',V/'weights.json');self.assertEqual(p.returncode,2);self.assertFalse(p.stdout)
    def test_holdout_denominator_is_declared(self):
        e=json.loads((V/'evaluation.json').read_bytes());r=e['heldout']['total']
        self.assertEqual(r['targets'],3*e['splits']['test']['games'])
        self.assertLessEqual(r['covered'],r['targets'])
        self.assertLessEqual(r['model_top1'],r['model_top3'])
        self.assertGreaterEqual(r['covered'],r['model_top3'])
if __name__=='__main__':unittest.main()
