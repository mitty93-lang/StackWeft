import json
from pathlib import Path
import unittest
from leafintake import load, measure, publish, rank, serial, split, stage, train, load_training

ROOT=Path(__file__).resolve().parent
RUN=ROOT/'verified-run'

class LeafTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'data/leaf.csv').read_bytes()
        cls.model,cls.ev,cls.test=train(cls.raw)
        cls.batch=load((RUN/'example.json').read_bytes())
        cls.approved=load((RUN/'example-review.json').read_bytes())
        cls.staged=(RUN/'example-stage.json').read_bytes()

    def test_training_and_real_benchmark(self):
        self.assertEqual(serial(self.model),(RUN/'weights.json').read_bytes())
        self.assertEqual(self.ev['holdout'],dict(correct=39,distance_held=8,shape_only=30))
        train_set,cal,test=split(load_training(self.raw))
        self.assertEqual((len(train_set),len(cal),len(test)),(220,60,60))
        self.assertEqual(len(set(train_set)|set(cal)|set(test)),340)

    def test_rank_matches_direct_geometry(self):
        for x in self.test.values():
            predicted=min((sum((a-b)**2/s**2 for a,b,s in zip(x,l,self.model['scale'])),int(k))
                          for k,l in self.model['centroids'].items())[1]
            self.assertEqual(predicted,rank(x,self.model)[0])

    def test_stage_and_publish_exact(self):
        self.assertEqual(serial(stage(self.batch,self.model)),self.staged)
        result=publish(self.staged,self.approved)
        self.assertEqual(serial(result),(RUN/'example-result.json').read_bytes())
        self.assertEqual((len(result['records']),len(result['excluded_ids'])),(3,2))

    def test_holds_unreviewed_row(self):
        changed=load(serial(self.approved))
        changed['decisions'].pop(next(iter(changed['decisions'])))
        with self.assertRaisesRegex(ValueError,'each record'):
            publish(self.staged,changed)

    def test_detects_changed_staging_bytes(self):
        with self.assertRaisesRegex(ValueError,'exact staged candidate'):
            publish(self.staged+b'\n',self.approved)

    def test_requires_nonempty_note_for_exception(self):
        changed=load(serial(self.approved))
        k=next(k for k,v in changed['decisions'].items() if v['decision']=='exclude')
        changed['decisions'][k].pop('note')
        with self.assertRaisesRegex(ValueError,'written disposition'):
            publish(self.staged,changed)

    def test_rejects_duplicate_keys_and_bad_features(self):
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'):
            load(b'{"x":1,"x":2}')
        with self.assertRaisesRegex(ValueError,'finite'):
            measure([1]*13+[float('nan')])
