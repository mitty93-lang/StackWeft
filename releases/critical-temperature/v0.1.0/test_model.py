import json
from pathlib import Path
import subprocess
import sys
import unittest
import inference as i

P=Path(__file__).parent/'verified-run'


class Tests(unittest.TestCase):
    def test_public_cli(self):
        r=subprocess.check_output([sys.executable,'inference.py',str(P/'example.json')])
        self.assertEqual(json.loads(r),i.read(P/'example-result.json'))

    def test_weights_are_complete(self):
        model=i.validate(i.read(P/'weights.json'))
        self.assertEqual(len(model['features']),81)
        self.assertEqual(len(model['trees']),24)
        for tree in model['trees']:
            self.assertGreater(len(tree),1)

    def test_invalid_fields(self):
        w=i.validate(i.read(P/'weights.json'));r=i.read(P/'example.json')
        with self.assertRaises(ValueError):i.predict(w,dict(r,critical_temp=100))
        r[w['features'][0]]=float('inf')
        with self.assertRaises(ValueError):i.predict(w,r)

    def test_bad_weight_split(self):
        w=i.read(P/'weights.json')
        w['trees'][0][0][2]=0
        with self.assertRaises(ValueError):i.validate(w)

    def test_exact_heldout_count_and_score(self):
        e=i.read(P/'evaluation.json');test=e['test']
        self.assertEqual(test['model']['total'],e['splits']['test']['rows'])
        self.assertEqual(sum(a['rows'] for a in e['splits'].values()),e['source_rows']-e['excluded_cross_group_rows'])
        self.assertEqual(len({a['sha256'] for a in e['splits'].values()}),3)
        self.assertLessEqual(test['portable_max_delta_k'],5.1e-9)
