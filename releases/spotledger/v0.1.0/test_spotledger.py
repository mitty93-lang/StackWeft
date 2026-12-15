from pathlib import Path
import unittest
from spotledger import (
    challenge, encode, evaluate, forecast, load, read_records, split, train)

ROOT=Path(__file__).resolve().parent
R=ROOT/'verified-run'

class SpotlightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=(ROOT/'data/flare.data2').read_bytes()
        cls.built=train(cls.raw)

    def test_exact_weights_and_assessment_bundle(self):
        for name,x in self.built.items():
            self.assertEqual(encode(x),(R/name).read_bytes())

    def test_group_holdout(self):
        tr,dv,ho=split(read_records(self.raw))
        self.assertEqual(tuple(map(len,(tr,dv,ho))),(677,201,188))
        sets=[{x for _,x,_ in rows} for rows in [tr,dv,ho]]
        self.assertFalse((sets[0]&sets[1])|(sets[0]&sets[2])|(sets[1]&sets[2]))

    def test_report_counts_and_scores(self):
        b=self.built['evaluation.json']
        self.assertEqual(b['holdout']['paired_model'], {'brier':0.15760915,'selected_actual_positive':24})
        self.assertEqual(b['holdout']['prior_activity_only'], {'brier':0.19248202,'selected_actual_positive':12})
        self.assertEqual(b['holdout']['constant'], {'brier':0.19316442,'selected_actual_positive':10})

    def test_invalid_feature(self):
        ch=load(R/'challenge.json'); ch['cases'][0]['features'][0]='Z'
        with self.assertRaisesRegex(ValueError,'feature code'):
            forecast(self.built['weights.json'],ch)

    def test_partial_and_duplicate_forecast(self):
        ch=self.built['challenge.json']; truth=self.built['truth.json']['labels']
        pred=load(R/'example.json'); pred['predictions'].pop()
        with self.assertRaisesRegex(ValueError,'incomplete'):
            evaluate(ch,pred,truth,47)
        pred['predictions'].append(pred['predictions'][0])
        with self.assertRaisesRegex(ValueError,'duplicate'):
            evaluate(ch,pred,truth,47)

    def test_stale_binding(self):
        ch=self.built['challenge.json']; truth=self.built['truth.json']['labels']
        pred=load(R/'example.json'); pred['challenge_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'does not bind'):
            evaluate(ch,pred,truth,47)

    def test_review_budget_is_strict(self):
        with self.assertRaisesRegex(ValueError,'budget'):
            evaluate(self.built['challenge.json'],self.built['example.json'],self.built['truth.json']['labels'],189)
