from pathlib import Path
import json
import tempfile
import unittest
import onnx
from interopmint import build, digest, read_data, split, verify

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'data/seeds_dataset.txt'
KIT = ROOT / 'verified-run'


class InteropMintTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build(DATA)
        cls.evaluation = json.loads(cls.files['evaluation.json'])

    def test_disjoint_balanced_split(self):
        training, hold = split(read_data(DATA))
        self.assertEqual((len(training), len(hold)), (150,60))
        self.assertFalse(set(x for x,_ in training) & set(x for x,_ in hold))
        self.assertEqual([sum(y == i for _,y in hold) for i in range(3)], [20]*3)

    def test_actual_onnx_model(self):
        model = onnx.load_from_string(self.files['model.onnx'])
        onnx.checker.check_model(model, full_check=True)
        self.assertEqual([n.op_type for n in model.graph.node], ['MatMul','Add','ArgMax'])
        self.assertEqual(self.evaluation['reference_parity'], 60)

    def test_benchmark(self):
        self.assertEqual(self.evaluation['holdout'], {'area_only':51,'majority':20,'top1':54})
        confusion = self.evaluation['confusion_rows_actual_columns_predicted']
        self.assertEqual(sum(confusion[i][i] for i in range(3)),54)

    def test_provenance(self):
        doc = json.loads(self.files['model.spdx.json'])
        self.assertEqual(doc['spdxVersion'], 'SPDX-2.3')
        self.assertEqual([f['checksums'][0]['checksumValue'] for f in doc['files']],
                         list(map(digest, (self.files['model.onnx'],self.files['weights.json'],DATA.read_bytes()))))
        self.assertEqual(doc['files'][-1]['licenseConcluded'],'CC-BY-4.0')

    def test_exact_export(self):
        self.assertEqual(self.files, verify(DATA, KIT))
        self.assertEqual(json.loads(self.files['example-result.json'])['labels'], ['Kama','Rosa','Canadian'])

    def test_detect_changed_model_before_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name, raw in self.files.items():
                (p/name).write_bytes(raw)
            with (p/'model.onnx').open('ab') as dst:
                dst.write(b'changed')
            with self.assertRaisesRegex(ValueError,'differs'):
                verify(DATA, p)

    def test_duplicate_measurements_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            dup = Path(tmp)/'dup.txt'
            orig = DATA.read_bytes()
            dup.write_bytes(orig+b'\n'+orig.splitlines()[0]+b'\n')
            with self.assertRaisesRegex(ValueError,'duplicate'):
                read_data(dup)
