"""ShelfPair: inspect wholesale product associations and rank leave-one-item-out suggestions."""
import argparse, csv, io, json, math, re, sys
from pathlib import Path

SKU=re.compile(r"[0-9]{5}[A-Z]{0,3}\Z",re.ASCII)
CAP=128
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"

def read(path, limit=16*1024*1024):
    with open(path,'rb') as stream: b=stream.read(limit+1)
    if len(b)>limit: raise ValueError('input file exceeds size limit')
    return b

def validate(m):
    if type(m) is not dict or m.get('schema')!='shelfpair.baskets.v1':
        raise ValueError('unexpected model schema')
    ids=m.get('items'); counts=m.get('support'); names=m.get('names'); pairs=m.get('pairs')
    size=m.get('training_baskets'); cfg=m.get('settings')
    integer=lambda x: type(x) is int
    if not isinstance(ids,list) or not 2<=len(ids)<=CAP or not all(type(x) is str and SKU.fullmatch(x) for x in ids) or ids!=sorted(set(ids)):
        raise ValueError('invalid SKU inventory')
    if not integer(size) or size<1 or not isinstance(counts,list) or len(counts)!=len(ids) or not all(integer(c) and 1<=c<=size for c in counts):
        raise ValueError('invalid basket support')
    if not isinstance(names,list) or len(names)!=len(ids) or not all(type(x) is str and 1<=len(x)<=128 and all(c.isprintable() for c in x) for x in names):
        raise ValueError('invalid names')
    if not isinstance(pairs,list) or len(pairs)!=len(ids):
        raise ValueError('invalid associations')
    for i,row in enumerate(pairs):
        if not isinstance(row,list) or len(row)!=i or not all(integer(c) and 0<=c<=min(counts[i],counts[j]) for j,c in enumerate(row)):
            raise ValueError('invalid pair support')
    if not isinstance(cfg,dict) or set(cfg)!={'smoothing','affinity','minimum_pair'} or not all(type(cfg[k]) in (int,float) and math.isfinite(cfg[k]) and 0<=cfg[k]<=1000 for k in cfg) or cfg['smoothing']<1 or not integer(cfg['minimum_pair']) or cfg['minimum_pair']<1:
        raise ValueError('invalid scoring settings')
    return m

def pair(m,a,b):
    return m['pairs'][max(a,b)][min(a,b)]

def score_candidates(m,ids,baseline=False):
    c=m['support']; N=m['training_baskets']; conf=m['settings']; size=len(m['items'])
    known=set(ids); ranked=[]
    for j in range(size):
        if j in known: continue
        p=c[j]/N
        example=None; lift=0.
        if not baseline:
            for i in ids:
                n=pair(m,i,j)
                if n<conf['minimum_pair']: continue
                lift_i=(n+conf['smoothing']*p)/(c[i]+conf['smoothing'])/p
                if lift_i>lift or lift_i==lift and (example is None or i<example): example,lift=i,lift_i
        score=math.log(p)+conf['affinity']*math.log(max(1.,lift))
        ranked.append((score,j,example,lift))
    return sorted(ranked,key=lambda a:(-a[0],m['items'][a[1]]))

def input_codes(tokens):
    if not isinstance(tokens,list) or not 1<=len(tokens)<=128 or any(type(x) is not str or not SKU.fullmatch(x) for x in tokens):
        raise ValueError('provide 1–128 product codes, using uppercase letters after five digits')
    return sorted(set(tokens))

def predict(m, request, allowed=None):
    if not isinstance(request,dict) or not {'items'}<=request.keys() or request.keys()-{'items','limit','baseline'}:
        raise ValueError('request needs items, optional limit and baseline')
    items=input_codes(request['items'])
    limit=request.get('limit',5)
    baseline=request.get('baseline',False)
    if type(limit) is not int or not 1<=limit<=50 or type(baseline) is not bool:
        raise ValueError('limit must be 1–50; baseline must be true or false')
    pos={c:i for i,c in enumerate(m['items'])}
    selected=[pos[x] for x in items if x in pos]
    unknown=[x for x in items if x not in pos]
    if not selected:
        return {'known_items':[],'unknown_items':unknown,'recommendations':[]}
    out=[]
    for score,j,i,lift in score_candidates(m,selected,baseline):
        if allowed is not None and m['items'][j] not in allowed: continue
        if len(out)==limit: break
        out.append({'sku':m['items'][j],'name':m['names'][j],'score':round(score,8),
                    'training_baskets':m['support'][j],'related_to':m['items'][i] if i is not None else None,
                    'pair_baskets':pair(m,i,j) if i is not None else 0,'lift':round(lift,8) if i is not None else None})
    return {'known_items':[m['items'][i] for i in selected],'unknown_items':unknown,'recommendations':out}

def annotated_plan(m, text, limit):
    # Catalog joins prevent suggesting products that are already in the basket or unavailable.
    rows=csv.DictReader(io.StringIO(text))
    if rows.fieldnames!=['sku','available']:
        raise ValueError('catalog CSV header must be sku,available')
    availability={}
    for row in rows:
        if None in row or not all(type(row.get(k)) is str for k in ('sku','available')) or not SKU.fullmatch(row['sku']) or row['available'] not in ('0','1') or row['sku'] in availability:
            raise ValueError(f'invalid/duplicate catalog row {rows.line_num}')
        availability[row['sku']]=row['available']=='1'
    if not availability:
        raise ValueError('catalog cannot be empty')
    allowed={sku for sku,ok in availability.items() if ok}
    return lambda items: predict(m,{'items':items,'limit':limit},allowed=allowed)['recommendations']

def batch(m, text, catalog, limit):
    choose=annotated_plan(m,catalog,limit)
    rows=csv.DictReader(io.StringIO(text))
    if rows.fieldnames!=['basket','items']:
        raise ValueError('basket CSV header must be basket,items; use | between product codes')
    seen=set(); out=[]
    for row in rows:
        if None in row or not isinstance(row.get('basket'),str) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}',row['basket']) or not isinstance(row.get('items'),str) or row['basket'] in seen:
            raise ValueError(f'invalid/duplicate basket row {rows.line_num}')
        seen.add(row['basket'])
        out.append({'basket':row['basket'],'suggestions':choose(row['items'].split('|'))})
        if len(out)>20000: raise ValueError('batch exceeds 20,000 baskets')
    if not out: raise ValueError('batch cannot be empty')
    return {'baskets':out}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=parser.add_subparsers(dest='op',required=True)
    rank=sub.add_parser('rank');rank.add_argument('request')
    plan=sub.add_parser('batch');plan.add_argument('baskets');plan.add_argument('catalog');plan.add_argument('--limit',type=int,default=5)
    a=parser.parse_args(argv)
    try:
        model=validate(json.loads(read(a.weights)))
        if a.op=='rank': val=predict(model,json.loads(read(a.request)))
        else:
            if not 1<=a.limit<=20: raise ValueError('batch limit must be 1–20')
            val=batch(model,read(a.baskets).decode('utf-8-sig'),read(a.catalog).decode('utf-8-sig'),a.limit)
        print(json.dumps(val,ensure_ascii=False,sort_keys=True)); return 0
    except (ValueError,OSError) as ex:
        print(str(ex),file=sys.stderr); return 2

if __name__=='__main__': raise SystemExit(main())
