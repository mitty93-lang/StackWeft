"""Independently score the 188 frozen historical cases using decimal arithmetic."""
import json
from decimal import Decimal
from pathlib import Path
import sys

def read(path): return json.loads(Path(path).read_bytes(),parse_float=Decimal)
fore=read(sys.argv[1]); truth=read(sys.argv[2])['labels']; report=read(sys.argv[3])
probs={r['id']:Decimal(r['p']) for r in fore['predictions']}
ranked=sorted(((-p,k) for k,p in probs.items()))
assert len(ranked)==len(truth)==188
assert set(probs)==set(truth)
brier=sum(((p-Decimal(truth[k]))**2 for k,p in probs.items()),Decimal(0))/188
assert brier.quantize(Decimal('0.00000001'))==report['brier']==Decimal('0.15760915')
leaders=[k for _,k in ranked[:47]]
assert leaders==report['review_ids'] and sum(truth[k] for k in leaders)==24
assert sum(truth.values())==45
print('Independent decimal score: 0.15760915; 24 correct positives found within 47 selected of 188 cases.')
