import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from verify_receipt_slots import COVERAGE, LEDGER, SCHEMA, validate_receipt_slots


class SlotTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.receipt = self.root / 'paired-cycle-20261214T1705Z.json'
        self.actual = '2026-12-14T17:05:00Z'
        self.stale = '2026-12-14T16:35:00Z'
        self.ledger([])
        self.coverage({})

    def coverage(self, evidence):
        (self.root / COVERAGE).write_text(json.dumps({"qualified_increment_evidence": evidence}))

    def ledger(self, rows):
        (self.root / LEDGER).write_text(json.dumps({
            'schema': 'stackweft.scheduled-slot-corrections.v1', 'corrections': rows}))

    def write(self, slot):
        self.receipt.write_text(json.dumps({
            'schema': SCHEMA, 'release': {'id': 'demo'}, 'scheduled_for': slot}))

    def pinned(self):
        self.write(self.stale)
        self.ledger([dict(receipt=self.receipt.name,
                          original_sha256=hashlib.sha256(self.receipt.read_bytes()).hexdigest(),
                          original_scheduled_for=self.stale,
                          corrected_scheduled_for=self.actual, release_id='demo')])

    def test_matching(self):
        self.write(self.actual)
        self.assertEqual(validate_receipt_slots(self.root), 1)

    def test_stale(self):
        self.write(self.stale)
        with self.assertRaisesRegex(ValueError, 'must equal'):
            validate_receipt_slots(self.root)

    def test_exact_historical_exception(self):
        self.pinned()
        self.assertEqual(validate_receipt_slots(self.root), 1)
        self.receipt.write_bytes(self.receipt.read_bytes() + b'\n')
        with self.assertRaisesRegex(ValueError, 'bytes or fields differ'):
            validate_receipt_slots(self.root)

    def test_missing_original_receipt(self):
        self.pinned()
        self.receipt.unlink()
        with self.assertRaisesRegex(ValueError, 'missing receipts'):
            validate_receipt_slots(self.root)

    def test_coverage_uses_corrected_occurrence(self):
        self.pinned()
        ref = {"receipt": f"publication/{self.receipt.name}", "cycle": self.stale}
        self.coverage({"SW-test": [ref]})
        with self.assertRaisesRegex(ValueError, 'coverage cycle must equal'):
            validate_receipt_slots(self.root)
        ref["cycle"] = self.actual
        self.coverage({"SW-test": [ref]})
        self.assertEqual(validate_receipt_slots(self.root), 1)
