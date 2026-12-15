"""Offline pinned expected-vs-actual numeric regression and reproducible Hahn1 fit."""
import argparse, collections, hashlib, json, re, sys
from decimal import Decimal, InvalidOperation, localcontext
from pathlib import Path

ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SCHEMA='tolerancedesk.numeric-case.v1'
MODEL='tolerancedesk.chebyshev.v1'
NIST='7e885af48e18a222033a66cb22b491f0f5bc761b652142c0d9b28132daf63956'
D=Decimal
ZERO=D(0)
CANDIDATES=(2,3,4,6,8)
LIMIT=2_000_000

def enc(x):return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds 2 MB')
    return p.read_bytes()
def decode(b):
    def unique(pairs):
        o={}
        for k,v in pairs:
            if k in o:raise ValueError('duplicate JSON field')
            o[k]=v
        return o
    return json.loads(b,object_pairs_hook=unique)
def fields(v,k):
    if type(v) is not dict or set(v)!=set(k):raise ValueError('invalid object fields')
def num(x):
    if type(x) not in (str,int) or len(str(x))>95 or not re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?',str(x),re.ASCII):
        raise ValueError('expected bounded finite decimal string or integer')
    q=D(x)
    if q and not -120<=q.adjusted()<=120:raise ValueError('number exceeds exponent limit')
    return q
def fmt(x):
    # Artifact format is invariant across decimal context, including signed zero.
    return '0' if not x else str(x.normalize())
def scorefmt(x):
    return fmt(x.quantize(D('1e-12')))
def ident(k):
    if type(k) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,95}',k):
        raise ValueError('invalid observation ID')
    return k
def mapping(o):
    if type(o) is not dict or not 1<=len(o)<=5000:raise ValueError('expected numeric observation object')
    for k in o:ident(k)
    return o
def compare(case,actual):
    fields(case,('schema','provenance','checks'));fields(actual,('observations',))
    if case['schema']!=SCHEMA or type(case['provenance']) is not str or not case['provenance']:
        raise ValueError('invalid reference schema or provenance')
    expected=mapping(case['checks']);got=mapping(actual['observations'])
    checks=[];issues=[]
    with localcontext() as ctx:
        ctx.prec=220
        for k in sorted(expected):
            r=expected[k];fields(r,('expected','absolute','relative'))
            expected_value,absolute,relative=[num(r[x]) for x in ('expected','absolute','relative')]
            if absolute<0 or not 0<=relative<=1:raise ValueError('invalid absolute/relative limits')
            if k not in got:
                issues.append({'id':k,'failure':'missing'});continue
            v=num(got[k]);delta=abs(expected_value-v);tol=max(absolute,relative*abs(expected_value));passed=delta<=tol
            checks.append({'id':k,'passed':passed,'deviation':fmt(delta),'allowed':fmt(tol)})
            if not passed:issues.append({'id':k,'failure':'outside_tolerance'})
        for k in sorted(set(got)-set(expected)):
            num(got[k]);issues.append({'id':k,'failure':'unexpected'})
    return {'schema':'tolerancedesk.result.v1','reference':case['provenance'],'checked':len(checks),'issues':issues,'checks':checks,'passed':not issues}
def source(p):
    raw=read(p)
    if sha(raw)!=NIST:raise ValueError('Hahn1 SHA-256 mismatch')
    lines=raw.decode('ascii').splitlines()
    head=next((i for i,r in enumerate(lines) if re.fullmatch(r'\s*data:\s*y\s+x\s*',r,re.I)),-1)
    if head<0:raise ValueError('Hahn1 data heading not found')
    rows=[]
    for line in lines[head+1:]:
        if not line.strip():continue
        columns=line.split()
        if len(columns)!=2:raise ValueError('expected paired NIST y and x')
        y,x=map(num,columns);rows.append((x,y))
    if len(rows)!=236:raise ValueError('expected 236 Hahn1 copper observations')
    return rows
def basis(t,k):
    b=[D(1)]
    if k:
        b.append(t)
        for i in range(2,k+1):b.append(2*t*b[-1]-b[-2])
    return b
def solve(a,b):
    n=len(b);m=[r.copy()+[y] for r,y in zip(a,b)]
    for k in range(n):
        row=max(range(k,n),key=lambda i:abs(m[i][k]))
        if abs(m[row][k])<D('1e-45'):raise ValueError('singular model system')
        m[k],m[row]=m[row],m[k];v=m[k][k];m[k]=[x/v for x in m[k]]
        for i in range(n):
            if i!=k:
                v=m[i][k]; m[i]=[a-v*b for a,b in zip(m[i],m[k])]
    return [r[-1] for r in m]
def fit(rows,k):
    with localcontext() as ctx:
        ctx.prec=60
        lo=min(x for x,y in rows);hi=max(x for x,y in rows);center=(lo+hi)/2;scale=(hi-lo)/2
        if not scale:raise ValueError('zero temperature span')
        terms=[(basis((x-center)/scale,k),y) for x,y in rows]
        gram=[[sum((t[i]*t[j] for t,y in terms),ZERO) for j in range(k+1)] for i in range(k+1)]
        right=[sum((t[i]*y for t,y in terms),ZERO) for i in range(k+1)]
        c=solve(gram,right)
        return {'schema':MODEL,'attribution':ATTR,'degree':k,'center':fmt(center),'scale':fmt(scale),
                'lower':fmt(lo),'upper':fmt(hi),'coefficients':[fmt(v.quantize(D('1e-32'))) for v in c],'source_sha256':NIST}
def model(w):
    fields(w,('schema','attribution','degree','center','scale','lower','upper','coefficients','source_sha256'))
    k=w['degree'];co=w['coefficients']
    if w['schema']!=MODEL or w['attribution']!=ATTR or w['source_sha256']!=NIST or k not in (0,)+CANDIDATES or type(k) is not int:
        raise ValueError('invalid model identity')
    if type(co) is not list or len(co)!=k+1:raise ValueError('bad coefficient shape')
    ce,sc,lo,hi=map(num,(w['center'],w['scale'],w['lower'],w['upper']))
    if not lo<hi or sc<=0 or ce!=(lo+hi)/2 or sc!=(hi-lo)/2:raise ValueError('invalid scale/domain')
    return k,ce,sc,lo,hi,list(map(num,co))
def evaluate(w,x):
    k,ce,sc,lo,hi,c=w
    if not lo<=x<=hi:raise ValueError('temperature outside fitted training range')
    with localcontext() as ctx:
        ctx.prec=60
        return sum((a*b for a,b in zip(c,basis((x-ce)/sc,k))),ZERO)
def predict(w,q):
    fields(q,('temperatures',));q=mapping(q['temperatures']);m=model(w)
    return {'observations':{k:scorefmt(evaluate(m,num(v))) for k,v in q.items()}}
def split(rows):
    # Endpoint groups always fit so heldout assesses interpolation only.
    lo=min(x for x,y in rows);hi=max(x for x,y in rows)
    sets=[[],[],[]]
    for x,y in rows:
        h=int(sha(fmt(x).encode())[:8],16)%10
        i=0 if x in (lo,hi) else 2 if h in (0,1) else 1 if h in (2,3) else 0
        sets[i].append((x,y))
    return sets
def mae(w,a):
    with localcontext() as ctx:
        ctx.prec=60; x=model(w)
        return scorefmt(sum((abs(evaluate(x,t)-y) for t,y in a),ZERO)/len(a))
def train(p,out):
    a,b,c=split(source(p))
    mods={k:fit(a,k) for k in CANDIDATES}
    dev={str(k):mae(w,b) for k,w in mods.items()}
    degree=min(CANDIDATES,key=lambda k:(D(dev[str(k)]),k))
    w=mods[degree]
    baseline=fit(a,0)
    e={'fit_rows':len(a),'development_rows':len(b),'heldout_rows':len(c),'development_mae':dev,'chosen_degree':degree,
       'heldout_mae':mae(w,c),'quadratic_baseline_mae':mae(mods[2],c),'mean_baseline_mae':mae(baseline,c),
       'holdout_sha256':sha(enc([(fmt(x),fmt(y)) for x,y in c])),'source_sha256':NIST}
    f={'temperatures':{f'hahn-{i}':fmt(x) for i,(x,y) in enumerate(c[:5])}}
    predicted=predict(w,f)
    out.mkdir()
    for k,x in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',predicted)]:(out/(k+'.json')).write_bytes(enc(x))
    return e
def cli():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('compare');a.add_argument('reference',type=Path);a.add_argument('actual',type=Path);a.add_argument('--reference-pin')
    a=s.add_parser('train');a.add_argument('nist_source',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    q=p.parse_args()
    try:
        status=0
        if q.cmd=='train':res=train(q.nist_source,q.out)
        elif q.cmd=='predict':res=predict(decode(read(q.weights)),decode(read(q.batch)))
        else:
            raw=read(q.reference)
            if q.reference_pin and sha(raw)!=q.reference_pin:raise ValueError('reference SHA-256 mismatch')
            res=compare(decode(raw),decode(read(q.actual)));status=0 if res['passed'] else 1
        sys.stdout.buffer.write(enc(res));return status
    except (ValueError,KeyError,TypeError,OSError,ArithmeticError) as e:print(f'ToleranceDesk: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(cli())
