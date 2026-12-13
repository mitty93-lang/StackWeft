import datetime as dt,json,pathlib,subprocess,sys,unittest
import rainwindow as r
R=pathlib.Path(__file__).parent; V=R/'verified-run'
class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.weights=r.validated(json.loads((V/'weights.json').read_bytes()))
        cls.example=(V/'example.csv').read_text()
    def cli(self,*args):
        return subprocess.run([sys.executable,str(R/'rainwindow.py'),*map(str,args)],capture_output=True,text=True,timeout=10)
    def test_estimate_from_three_actual_days(self):
        q=self.cli('estimate',V/'example.csv')
        self.assertEqual(q.returncode,0,q.stderr)
        self.assertEqual(json.loads(q.stdout),json.loads((V/'example-result.json').read_bytes()))
    def test_audit_actual_station_records(self):
        q=self.cli('audit',V/'example.csv')
        self.assertEqual(q.returncode,0,q.stderr)
        a=json.loads(q.stdout);self.assertEqual(a['observations'],3);self.assertFalse(a['gaps'])
    def test_walk_actual_next_day_and_no_future_leak(self):
        q=self.cli('walk',V/'walk-example.csv')
        self.assertEqual(q.returncode,0,q.stderr)
        got=[json.loads(line) for line in q.stdout.splitlines()]
        self.assertEqual(got,json.loads((V/'example-walk.json').read_bytes()))
        rows=r.parse((V/'walk-example.csv').read_text())
        d,lo,hi,p=rows[-1]; rows[-1]=(d,lo,hi,0 if p else 1)
        changed=list(r.backtest(self.weights,rows))
        self.assertEqual(got[0]['probability_by_method'],changed[0]['probability_by_method'])
        self.assertNotEqual(got[0]['observed'],changed[0]['observed'])
    def test_gap_audit_and_no_imputation(self):
        rows=r.parse(self.example); d,lo,hi,p=rows[-1];rows[-1]=(d+dt.timedelta(days=1),lo,hi,p)
        self.assertEqual(r.audit(rows)['missing_days'],1)
        self.assertRaises(ValueError,r.predict,self.weights,rows)
        self.assertEqual(list(r.backtest(self.weights,rows)),[])
    def test_duplicate_dates_rejected(self):
        self.assertRaises(ValueError,r.parse,self.example+self.example.strip().splitlines()[-1]+'\n')
    def test_ranges_rejected(self):
        h, l, *_=self.example.splitlines()
        d,*_=l.split(',')
        self.assertRaises(ValueError,r.parse,h+'\n'+d+',500,200,0\n')
    def test_helper_rejects_incorrect_weight_dimensions(self):
        self.assertRaises(ValueError,r.validated,dict(self.weights,scale=[0.]))
    def test_estimate_bad_csv_fails_closed(self):
        q=self.cli('estimate',V/'example-result.json')
        self.assertEqual(q.returncode,2);self.assertFalse(q.stdout)
    def test_chronological_holdout_receipt(self):
        z=json.loads((V/'evaluation.json').read_bytes())
        train=z['partitions']['train'];dev=z['partitions']['dev'];test=z['partitions']['test']
        self.assertLess(train['last'],dev['first']);self.assertLess(dev['last'],test['first'])
        for report in z['heldout'].values():
            self.assertEqual(report['rows'],test['rows']);self.assertTrue(0<=report['brier']<=1)
if __name__=='__main__':unittest.main()
