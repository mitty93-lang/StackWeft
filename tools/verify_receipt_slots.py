"""Reject a mismatched nominal slot, except for exact pinned historical receipts."""
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re

SCHEMA = 'stackweft.release-receipt.v1'
LEDGER = 'scheduled-slot-corrections-v1.json'


def nominal_slot(name):
    match = re.fullmatch(r'paired-cycle-(\d{8}T\d{4}Z)\.json', name)
    if not match:
        raise ValueError(f'invalid release receipt filename: {name}')
    return datetime.strptime(match.group(1), '%Y%m%dT%H%MZ').strftime('%Y-%m-%dT%H:%M:00Z')


def validate_receipt_slots(publication):
    ledger = json.loads((publication / LEDGER).read_bytes())
    if ledger['schema'] != 'stackweft.scheduled-slot-corrections.v1':
        raise ValueError('invalid scheduled-slot correction schema')
    allow = {}
    for row in ledger['corrections']:
        name = row['receipt']
        if name in allow or nominal_slot(name) != row['corrected_scheduled_for']:
            raise ValueError(f'invalid scheduled-slot correction: {name}')
        allow[name] = row
    verified = 0
    for receipt in sorted(publication.glob('paired-cycle-*.json')):
        raw = receipt.read_bytes()
        data = json.loads(raw)
        row = allow.pop(receipt.name, None)
        if data.get('schema') != SCHEMA:
            if row:
                raise ValueError(f'correction points to wrong schema: {receipt.name}')
            continue
        observed, expected = data['scheduled_for'], nominal_slot(receipt.name)
        if row:
            if (observed == expected or observed != row['original_scheduled_for']
                    or data['release']['id'] != row['release_id']
                    or hashlib.sha256(raw).hexdigest() != row['original_sha256']):
                raise ValueError(f'corrected receipt bytes or fields differ: {receipt.name}')
        elif observed != expected:
            raise ValueError(f'scheduled_for {observed!r} must equal {expected!r}: {receipt.name}')
        verified += 1
    if allow:
        raise ValueError(f'corrections point to missing receipts: {", ".join(sorted(allow))}')
    return verified


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('publication', type=Path)
    print(f'Validated {validate_receipt_slots(parser.parse_args().publication)} versioned paired receipts.')
