import csv,json,subprocess,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parent
class Test(unittest.TestCase):
    def cli(self,*a):
        return subprocess.run([sys.executable,'-I',str(R/'annealdesk.py'),*map(str,a)],capture_output=True,text=True)
    def test_real_input(self):
        r=self.cli('review',R/'verified-run/example.csv');self.assertEqual(r.returncode,0)
        self.assertEqual(len(json.loads(r.stdout)['records']),3)
    def test_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'again';r=self.cli('train',p);self.assertEqual(r.returncode,0,r.stderr)
            for name in ('weights.json','evaluation.json'):
                self.assertEqual((p/name).read_bytes(),(R/'verified-run'/name).read_bytes())
    def test_oracle(self):
        d=json.loads((R/'verified-run/evaluation.json').read_text())
        with (R/'anneal.data').open() as f: train={tuple(x[:-1]) for x in csv.reader(f)}
        got=[]
        with (R/'anneal.test').open() as f:
            for x in csv.reader(f):
                if tuple(x[:-1]) not in train:got.append(x[-1]);train.add(tuple(x[:-1]))
        self.assertEqual((len(got),got.count('3')),(96,74));self.assertEqual((d['model_correct'],d['baseline_correct'],d['model_macro']),(91,74,.775))
    def bad(self,row):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'a.csv';p.write_text(','.join(row)+'\n');return self.cli('review',p)
    def test_bad_shape(self):
        r=self.bad(['?']*39);self.assertEqual((r.returncode,r.stdout),(2,''))
    def test_empty_features(self):
        r=self.bad(['?']*38);self.assertEqual(json.loads(r.stdout)['records'][0]['state'],'insufficient_metadata')
    def test_unseen(self):
        with (R/'verified-run/example.csv').open() as f:row=next(csv.reader(f))
        row[0]='UNSEEN';r=self.bad(row);self.assertEqual(json.loads(r.stdout)['records'][0]['state'],'review_unseen')
    def test_keys_are_full(self):
        w=json.loads((R/'verified-run/weights.json').read_text())
        self.assertEqual(sum(w['classes'].values()),798)
        self.assertTrue({3,4,8}.isdisjoint(w['columns']))
