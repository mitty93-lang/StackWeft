"""Offline audit and global token reconciliation for declared opaque sRGB contrast relationships."""
import argparse,itertools,json,math,re,sys
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
LIMIT=100_000
RULE={'text-aa':4.5,'large-aa':3.,'text-aaa':7.,'large-aaa':4.5,'nontext-aa':3.}
def dump(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def json_data(p):
    if not p.is_file() or p.stat().st_size>200000:raise ValueError('unsupported palette file')
    def obj(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(p.read_bytes(),object_pairs_hook=obj)
def token(s):
    if not isinstance(s,str) or not re.fullmatch('[a-z][a-z0-9-]{0,59}',s):raise ValueError('invalid color token or check ID')
    return s
def rgb(s):
    if not isinstance(s,str) or not re.fullmatch('#[0-9A-Fa-f]{6}',s):raise ValueError('expected opaque 6-digit sRGB hex')
    return tuple(int(s[i:i+2],16) for i in [1,3,5])
def luminance(s):
    vals=[x/255 for x in rgb(s)]
    def f(c):return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return sum(f(x)*y for x,y in zip(vals,(.2126,.7152,.0722)))
def ratio(a,b):
    x,y=sorted((luminance(a),luminance(b)))
    return (y+.05)/(x+.05)
def validate(x):
    if not isinstance(x,dict) or set(x)!={'schema','tokens','checks'} or x['schema']!='paletteassist.plan.v1':
        raise ValueError('unsupported palette plan')
    t=x['tokens'];c=x['checks']
    if not isinstance(t,dict) or not isinstance(c,list) or not 2<=len(t)<=96 or not 1<=len(c)<=400:
        raise ValueError('unsupported palette size')
    for k,v in t.items():
        token(k)
        if not isinstance(v,dict) or set(v)!={'current','alternatives','importance'} or type(v['importance']) is not int or not 1<=v['importance']<=100:
            raise ValueError('invalid token metadata')
        rgb(v['current'])
        a=v['alternatives']
        if not isinstance(a,list) or len(a)>12:raise ValueError('unsupported number of candidates')
        for s in a:rgb(s)
        if len(set(s.lower() for s in [v['current'],*a]))!=1+len(a):raise ValueError('duplicate candidate')
    ids=set()
    for r in c:
        if not isinstance(r,dict) or set(r)!={'id','foreground','background','rule'} or token(r['id']) in ids or r['rule'] not in RULE or any(k not in t for k in [r['foreground'],r['background']]) or r['foreground']==r['background']:
            raise ValueError('invalid or duplicate contrast check')
        ids.add(r['id'])
    return t,c
def audit(t,c):
    rows=[]
    for q in c:
        r=ratio(t[q['foreground']],t[q['background']]);need=RULE[q['rule']]
        rows.append({**q,'ratio':round(r,12),'threshold':need,'pass':r>=need})
    return rows
def solve(tokens,checks):
    keys=sorted(tokens)
    cand={k:sorted({x.lower() for x in [tokens[k]['current'],*tokens[k]['alternatives']]}) for k in keys}
    n=math.prod(len(cand[k]) for k in keys)
    if n>LIMIT:raise ValueError('candidate combinations exceed bounded exact search')
    positions={k:i for i,k in enumerate(keys)}
    # Precompute exact unrounded satisfaction separately per role/state.
    pair=[(positions[q['foreground']],positions[q['background']],
        {(a,b) for a in cand[q['foreground']] for b in cand[q['background']] if ratio(a,b)>=RULE[q['rule']]})
        for q in checks]
    cost={k:{c:tokens[k]['importance']*sum((a-b)**2 for a,b in zip(rgb(c),rgb(tokens[k]['current']))) for c in cand[k]} for k in keys}
    best=None;count=0
    for vs in itertools.product(*(cand[k] for k in keys)):
        if not all((vs[i],vs[j]) in allowed for i,j,allowed in pair):continue
        count+=1
        score=(sum(cost[k][v] for k,v in zip(keys,vs)),vs)
        if best is None or score<best:best=score
    return {'candidate_space':n,'valid_assignments':count,'cost':None if best is None else best[0],
        'selected':None if best is None else dict(zip(keys,best[1]))}
def run(x,repair):
    t,c=validate(x); current={k:v['current'].lower() for k,v in t.items()};old=audit(current,c)
    fixed=solve(t,c) if repair else None
    hold=not all(q['pass'] for q in old)
    changed={}
    if fixed is not None and fixed['selected'] is not None:
        chosen=fixed['selected']; changed={k:{'before':v,'after':chosen[k]} for k,v in current.items() if chosen[k]!=v}
        fixed['checks']=audit(chosen,c);hold=False
    return {'schema':'paletteassist.report.v1','status':'HOLD' if hold else 'PASS',
        'author':CREDIT,'original_checks':old,'repair_result':fixed,'changes':changed}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('--repair',action='store_true');a=p.parse_args()
    try:
        r=run(json_data(a.plan),a.repair);sys.stdout.buffer.write(dump(r))
        return 3 if r['status']=='HOLD' else 0
    except (TypeError,ValueError,KeyError,OSError) as e:
        print(f'paletteassist: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
