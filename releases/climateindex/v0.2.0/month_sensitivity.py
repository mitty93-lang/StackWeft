"""Exact retrospective paired omission analysis of frozen NOAA monthly results."""
import argparse, hashlib, itertools, json, sys
from pathlib import Path
from decimal import Decimal as D
import climateindex as b
import vintage_audit as v
def analyze(raw):
    rows=json.loads(raw)['later']['rows']
    expected=[f'2025-{m:02d}' for m in range(1,13)]
    if [r['month'] for r in rows]!=expected:raise ValueError('expected twelve ordered 2025 months')
    errors={}
    for r in rows:
        o=D(str(r['observed_f']));a=D(str(r['reference_f']['pooled']));c=D(str(r['reference_f']['linear40']))
        if not all(t.is_finite() for t in (o,a,c)):raise ValueError('non-finite data')
        errors[r['month']]=abs(o-a)-abs(o-c)
    cases=[]
    for n in (0,1,2):
        outcomes=[]
        for omit in itertools.combinations(expected,n):
            e=sum((val for m,val in errors.items() if m not in omit),D(0))
            outcomes.append(dict(omitted=list(omit),difference_f=str(e),lower_error='linear40' if e>0 else 'pooled' if e<0 else 'tie'))
        cases.append(dict(omission_count=n,cases=outcomes,linear40_lower=sum(r['lower_error']=='linear40' for r in outcomes),pooled_lower=sum(r['lower_error']=='pooled' for r in outcomes),ties=sum(r['lower_error']=='tie' for r in outcomes)))
    return dict(schema='climateindex.month-omission.v1',vintage_receipt_sha256=hashlib.sha256(raw).hexdigest(),cases=cases,default_changed=False,refit_performed=False,scope='retrospective sensitivity, not forecast or selection rule')
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('receipt',type=Path);p.add_argument('sha256');p.add_argument('--verify',type=Path);a=p.parse_args()
    try:
        if a.receipt.stat().st_size>1_000_000:raise ValueError('bounded receipt required')
        raw=a.receipt.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=a.sha256:raise ValueError('independent receipt digest mismatch')
        paths=argparse.Namespace(old=b.DEFAULT_DATA,extended=v.ROOT/'data/noaa-conus-2025-extension.csv',separate=v.ROOT/'data/noaa-conus-2025-separate.csv',frozen_weights=b.DEFAULT_MODEL)
        if raw!=b.format_json(v.audit(paths)).encode():raise ValueError('exact source and model replay required')
        out=(json.dumps(analyze(raw),sort_keys=True,indent=2)+'\n').encode()
        if a.verify:
            if a.verify.stat().st_size>100_000 or a.verify.read_bytes()!=out:raise ValueError('exact report differs')
            out=(json.dumps(dict(verified=True,report_sha256=hashlib.sha256(out).hexdigest()),sort_keys=True)+'\n').encode()
        sys.stdout.buffer.write(out)
    except (OSError,ValueError,KeyError,TypeError,ArithmeticError) as e:p.exit(2,'Held: '+str(e)+'\n')
if __name__=='__main__':main()
