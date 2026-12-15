"""Classify a historical 10-feature vowel vector with frozen class prototypes."""
import argparse, hashlib, json, math, statistics, sys, zipfile
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='65af0381f52f1805cd0e0c18e84652a95da6bd6e0288337e6642e4b6d5f51018'
SCHEMA='vowelfacet.prototype.v1'
def canonical(v):return (json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def sha(v):return hashlib.sha256(v).hexdigest()
def read(p,limit=1000000):
    if p.stat().st_size>limit:raise ValueError('input too large')
    return p.read_bytes()
def vector(x):
    if type(x) is not list or len(x)!=10 or any(type(v) not in (int,float) or not -100<=v<=100 for v in x):
        raise ValueError('expected exactly ten finite LPC-derived features')
    return x
def source(p):
    b=read(p)
    if sha(b)!=PIN:raise ValueError('source SHA-256 mismatch')
    with zipfile.ZipFile(p) as z:
        rec=z.getinfo('vowel-context.data')
        if rec.file_size>100000:raise ValueError('oversized dataset member')
        records=z.read(rec).decode('ascii')
    a=[]; b=[]
    seen=set()
    for ln in records.splitlines():
        if not ln.strip():continue
        r=ln.split()
        if len(r)!=14:raise ValueError('invalid dataset columns')
        split,g,unused=map(int,r[:3])
        label=int(r[-1]); x=vector(list(map(float,r[3:-1])))
        if split not in (0,1) or not 0<=label<11 or not (0<=g<=7 if split==0 else 8<=g<=14):
            raise ValueError('official split changed')
        k=(g,label,tuple(x))
        if k in seen:raise ValueError('duplicated utterance')
        seen.add(k);(a if split==0 else b).append((g,label,x))
    if len(a)!=528 or len(b)!=462:raise ValueError('dataset count changed')
    return a,b
def mean(xs):return [round(statistics.mean(col),10) for col in zip(*xs)]
def fit(rows,recipe):
    xs=[x for _,_,x in rows]
    scales=[round(statistics.pvariance(c),10) or 1 for c in zip(*xs)]
    p=[[] for _ in range(11)]
    for c in range(11):
        seq=[x for _,y,x in rows if y==c]
        if recipe=='centroid':p[c]=[mean(seq)]
        elif recipe=='speaker-prototypes':
            p[c]=[mean([x for g,y,x in rows if y==c and g==group]) for group in sorted({g for g,_,_ in rows})]
        else:
            # Train supervised prototypes within each class using deterministic farthest seeds.
            first=min(seq); chosen=[first]
            for _ in range(3):
                chosen.append(max(seq,key=lambda x:(min(dist(x,y,scales) for y in chosen),x)))
            for _ in range(10):
                clusters=[[] for _ in chosen]
                for x in seq:clusters[min(range(len(chosen)),key=lambda i:dist(x,chosen[i],scales))].append(x)
                updated=[mean(c) if c else prior for c,prior in zip(clusters,chosen)]
                if updated==chosen:break
                chosen=updated
            p[c]=chosen
    return {'schema':SCHEMA,'attribution':ATTR,'data_sha256':PIN,'recipe':recipe,'variance':scales,'prototypes':p}
def dist(x,y,s):return sum((a-b)**2/c for a,b,c in zip(x,y,s))
def validate(w):
    if not isinstance(w,dict) or set(w)!=set(('schema','attribution','data_sha256','recipe','variance','prototypes')) or w['schema']!=SCHEMA or w['attribution']!=ATTR or w['data_sha256']!=PIN:raise ValueError('invalid weight envelope')
    if w['recipe'] not in ('centroid','speaker-prototypes','kmeans4') or type(w['variance']) is not list or len(w['variance'])!=10 or any(type(y) not in (int,float) or not 0<y<10000 for y in w['variance']):
        raise ValueError('invalid scale or recipe')
    p=w['prototypes']
    if type(p) is not list or len(p)!=11 or any(type(row) is not list or not 1<=len(row)<=8 for row in p):raise ValueError('invalid prototype dimensions')
    for prototypes in p:
        for point in prototypes:vector(point)
    return w
def classify(w,x):
    scores=[min(dist(x,p,w['variance']) for p in model) for model in w['prototypes']]
    i=min(range(11),key=scores.__getitem__)
    return {'class':i,'distance':round(scores[i],9)}
def predict(w,q):
    validate(w)
    if type(q) is not dict or set(q)!= {'vectors'} or type(q['vectors']) is not list or not 1<=len(q['vectors'])<=5000:raise ValueError('invalid prediction batch')
    return {'predictions':[classify(w,vector(x)) for x in q['vectors']]}
def evaluate(w,rows):return sum(classify(w,x)['class']==y for _,y,x in rows)
def train(p,o):
    a,b=source(p)
    recipes=('centroid','speaker-prototypes','kmeans4')
    dev={k:0 for k in recipes}
    for g in range(8):
        left=[x for x in a if x[0]!=g];right=[x for x in a if x[0]==g]
        for k in recipes:dev[k]+=evaluate(fit(left,k),right)
    k=max(recipes,key=dev.__getitem__)
    model=fit(a,k); base=fit(a,'centroid')
    # The old published task has balanced classes: fixed class 0 is a 1/11 baseline.
    report={'train_rows':len(a),'test_rows':len(b),'training_speakers':8,'holdout_speakers':7,'test_sha256':sha(canonical(b)),
            'grouped_cv_correct':dev,'chosen':k,'test_correct':evaluate(model,b),'centroid_baseline_correct':evaluate(base,b),
            'fixed_class_baseline_correct':sum(y==0 for _,y,_ in b)}
    f={'vectors':[x for _,_,x in b[:4]]}
    o.mkdir()
    for k,v in [('weights',model),('evaluation',report),('fixture',f),('fixture-result',predict(model,f))]:
        (o/(k+'.json')).write_bytes(canonical(v))
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
    a=sub.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    q=p.parse_args()
    try:
        v=train(q.source,q.out) if q.cmd=='train' else predict(json.loads(read(q.weights)),json.loads(read(q.batch)))
        sys.stdout.buffer.write(canonical(v));return 0
    except (ValueError,OSError,KeyError,zipfile.BadZipFile) as e:print(f'VowelFacet: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
