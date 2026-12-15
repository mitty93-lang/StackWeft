"""Materialize an expected-output case and independent workload from NIST Hahn1."""
import argparse,re
from decimal import Decimal,localcontext
from pathlib import Path
from tolerancedesk import NIST,SCHEMA,enc,read,sha,source,fmt
D=Decimal
def create(p,out):
    d=read(p)
    if sha(d)!=NIST:raise ValueError('Hahn1 SHA-256 mismatch')
    rows=source(p);parts=[]
    for line in d.decode('ascii').splitlines():
        if re.match(r'\s*b[1-7]\s*=',line):parts.append(line.split()[-2])
    if len(parts)!=7:raise ValueError('missing certified coefficients')
    xs=[str(rows[i][0]) for i in (0,20,41,66,90,119,145,172,200,235)]
    results={}
    with localcontext() as ctx:
        ctx.prec=60
        b=list(map(D,parts))
        for i,q in enumerate(xs):
            x=D(q);numer=sum((c*(x**j) for j,c in enumerate(b[:4])),D(0))
            denom=1+sum((c*(x**(j+1)) for j,c in enumerate(b[4:])),D(0))
            results[f'hahn-{i}']={'expected':fmt((numer/denom).quantize(D('1e-16'))),'absolute':'1e-9','relative':'1e-10'}
    out.mkdir()
    (out/'reference.json').write_bytes(enc({'schema':SCHEMA,'provenance':f'NIST Hahn1 certified rational coefficients; source {NIST}','checks':results}))
    (out/'rational-input.json').write_bytes(enc({'coefficients':parts,'temperatures':{f'hahn-{i}':x for i,x in enumerate(xs)}}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('output',type=Path);q=p.parse_args()
    try:create(q.source,q.output)
    except (ValueError,OSError,ArithmeticError) as e:p.exit(2,f'NIST fixture: {e}\n')
