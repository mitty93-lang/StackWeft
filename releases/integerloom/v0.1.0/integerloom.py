"""IntegerLoom: offline fixed-point dense inference and reproducible model training."""
import argparse, collections, csv, hashlib, json, sys, zipfile
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path

ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SCHEMA='integerloom.dense.v1'
FEATURES='alcohol malic_acid ash alcalinity_of_ash magnesium total_phenols flavanoids nonflavanoid_phenols proanthocyanins color_intensity hue od280_od315 proline'.split()
BOUND=2*10**9
ACC=(1<<63)-1
SCALE=1000000
QUANTUM=10**12

def enc(obj):
    return (json.dumps(obj,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def sha(data):
    return hashlib.sha256(data).hexdigest()
def bounded(path, limit=2_000_000):
    if path.stat().st_size>limit:
        raise ValueError('input exceeds byte limit')
    return path.read_bytes()
def load(path):
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result: raise ValueError('duplicate JSON field')
            result[k]=v
        return result
    return json.loads(bounded(path),object_pairs_hook=unique)
def cell(value):
    if type(value) not in (int,str) or len(str(value))>32:
        raise ValueError('feature must be integer or decimal text')
    n=Decimal(value)
    if not n.is_finite() or abs(n)>BOUND/SCALE:
        raise ValueError('feature not finite or out of bounds')
    scaled=n*SCALE
    if scaled!=scaled.to_integral_value():
        raise ValueError('feature precision exceeds six decimal places')
    return int(scaled)
def exact_fields(obj, keys):
    if not isinstance(obj,dict) or set(obj)!=set(keys): raise ValueError('invalid document fields')
def model(w):
    exact_fields(w,('schema','attribution','input_scale','features','classes','coefficients','offsets','source_sha256'))
    if w['schema']!=SCHEMA or w['attribution']!=ATTR or w['input_scale']!=SCALE:
        raise ValueError('unrecognized artifact contract')
    f=w['features']; cs=w['classes']; rows=w['coefficients']; off=w['offsets']
    if any(type(x) is not list for x in (f,cs,rows,off)) or not 1<=len(f)<=128 or not 2<=len(cs)<=64:
        raise ValueError('invalid dimensions')
    if any(type(x) is not str or not x or len(x)>80 for x in f+cs) or len(set(f))!=len(f) or len(set(cs))!=len(cs):
        raise ValueError('invalid feature or class names')
    if len(rows)!=len(cs) or len(off)!=len(cs):raise ValueError('invalid output dimensions')
    for row,bias in zip(rows,off):
        if type(row) is not list or len(row)!=len(f) or any(type(x) is not int or abs(x)>ACC for x in row+[bias]):
            raise ValueError('invalid coefficients')
        if abs(bias)+BOUND*sum(map(abs,row))>ACC:
            raise ValueError('model exceeds portable signed 64-bit accumulation')
    s=w['source_sha256']
    if type(s) is not str or len(s)!=64 or any(x not in '0123456789abcdef' for x in s):raise ValueError('invalid source pin')
    return f,cs,rows,off
def score(x,m):
    _,cs,rows,b=m
    scores=[o+sum(a*p for a,p in zip(row,x)) for row,o in zip(rows,b)]
    idx=max(range(len(cs)),key=scores.__getitem__)
    return {'class':cs[idx],'scores':dict(zip(cs,scores)), 'top_margin':sorted(scores)[-1]-sorted(scores)[-2]}
def predict(w,b):
    m=model(w)
    exact_fields(b,('rows',))
    if type(b['rows']) is not list or not 1<=len(b['rows'])<=10000:raise ValueError('invalid batch size')
    f=m[0]; result=[]
    for row in b['rows']:
        exact_fields(row,f)
        result.append(score([cell(row[k]) for k in f],m))
    return {'rows':result}
def source(p,pin):
    raw=bounded(p)
    if sha(raw)!=pin:raise ValueError('dataset SHA-256 mismatch')
    with zipfile.ZipFile(p) as z:
        names=[i for i in z.infolist() if i.filename=='wine.data']
        if len(names)!=1 or names[0].file_size>100000:raise ValueError('invalid Wine archive')
        s=z.read(names[0]).decode('ascii')
    out={}
    for r in csv.reader(s.splitlines()):
        if not r:continue
        if len(r)!=14 or r[0] not in ('1','2','3'):raise ValueError('invalid Wine row')
        key=tuple(cell(v) for v in r[1:])
        if key in out:raise ValueError('duplicate measurement row')
        out[key]=r[0]
    if len(out)!=178:raise ValueError('expected 178 authentic measurements')
    return sorted(out.items())
def split(data):
    train=[]; test=[]
    for label in ('1','2','3'):
        group=sorted((item for item in data if item[1]==label),key=lambda x:sha(enc(x[0])))
        test.extend(group[:len(group)//4]);train.extend(group[len(group)//4:])
    return train,test
def train(p,pin,o):
    a,b=split(source(p,pin))
    labels=['1','2','3']; n=len(FEATURES)
    cols=list(zip(*(x for x,y in a)))
    μ=[Fraction(sum(c),len(c)) for c in cols]
    variance=[sum((x-m)**2 for x in c)/len(c) or 1 for c,m in zip(cols,μ)]
    means=[]
    for label in labels:
        items=[x for x,y in a if y==label]
        means.append([Fraction(sum(c),len(items)) for c in zip(*items)])
    coeff=[[round(2*v/s*QUANTUM) for v,s in zip(c,variance)] for c in means]
    offsets=[round(-sum(v*v/s for v,s in zip(c,variance))*QUANTUM) for c in means]
    w={'schema':SCHEMA,'attribution':ATTR,'input_scale':SCALE,'features':FEATURES,'classes':labels,'coefficients':coeff,'offsets':offsets,'source_sha256':pin}
    m=model(w)
    major=collections.Counter(y for x,y in a).most_common(1)[0][0]
    correct=collections.Counter(); disagree=0; conf={y:{p:0 for p in labels} for y in labels}
    for x,y in b:
        chosen=score(x,m)['class']; conf[y][chosen]+=1
        exact=min(range(len(labels)),key=lambda i:sum((v-q)**2/s for v,q,s in zip(x,means[i],variance)))
        raw=min(range(len(labels)),key=lambda i:sum((v-q)**2 for v,q in zip(x,means[i])))
        correct['integer']+=chosen==y;correct['raw_centroid']+=labels[raw]==y;correct['majority']+=major==y
        disagree+=chosen!=labels[exact]
    e={'train_rows':len(a),'holdout_rows':len(b),'holdout_sha256':sha(enc(b)),'correct':dict(correct),'rational_vs_integer_disagreements':disagree,'integer_confusion':conf}
    batch={'rows':[dict(zip(FEATURES,[format(Decimal(v)/SCALE,'f') for v in x])) for x,y in b[:3]]}
    o.mkdir()
    for name,obj in [('weights',w),('evaluation',e),('fixture',batch),('fixture-result',predict(w,batch))]:
        (o/(name+'.json')).write_bytes(enc(obj))
    return e
def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path);a.add_argument('--pin')
    a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('source_sha256');a.add_argument('out',type=Path)
    args=p.parse_args()
    try:
        if args.cmd=='train':out=train(args.source,args.source_sha256,args.out)
        else:
            if args.pin and sha(bounded(args.weights))!=args.pin:raise ValueError('weights SHA-256 mismatch')
            out=predict(load(args.weights),load(args.batch))
        sys.stdout.buffer.write(enc(out))
        return 0
    except (ValueError,OSError,TypeError,InvalidOperation,zipfile.BadZipFile) as exc:
        print(f'IntegerLoom: {exc}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
