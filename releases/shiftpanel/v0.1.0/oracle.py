"""Independently verify sample and held-out MAE directly from recorded values."""
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path
import sys

def read(p):return json.loads(Path(p).read_bytes(),parse_float=Decimal)
w=read(sys.argv[1])
e=read(sys.argv[2])
x=read(sys.argv[3])
out=read(sys.argv[4])
q=w['weekday_weight']
expected=(q*w['weekday_medians'][str(x['weekday'])]+(1-q)*x['recent_median']).quantize(
    Decimal('.001'),rounding=ROUND_HALF_UP)
assert out['estimate']==expected==Decimal('258.341')
calc=(sum(abs(r['actual']-r['estimate']) for r in e['records'])/12).quantize(Decimal('.000001'))
assert calc==e['holdout']['estimate']==Decimal('47.823417')
print('Independent decimal result: first holdout prediction 258.341 archive units; holdout MAE 47.823417.')
