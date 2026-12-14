"""GlassFold: reproducible local model and saved-score evaluation harness."""
import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile

CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE_SHA='499c07a17115bf63100bb19cc1fdefad7f464bf5dc2b168930fa2071fd6b6e65'
LABELS=('1','2','3','5','6','7')
FIELDS=('RI','Na','Mg','Al','Si','K','Ca','Ba','Fe')
HOME=Path(__file__).resolve().parent

def stable(x):
    return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def digest(b): return hashlib.sha256(b).hexdigest()

def read(path):
    def unique(pairs):
        obj={}
        for k,v in pairs:
            if k in obj:
                raise ValueError('duplicate object field')
            obj[k]=v
        return obj
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique)

def prob(x):
    if type(x) not in (int,float) or not 0<=x<=1 or not math.isfinite(x):
        raise ValueError('expected numeric unit probability')
    return x

def order(labels,scores):
    return sorted(labels,key=lambda k:(-scores[k],k))

def checked_scores(labels,scores):
    if type(scores)!=dict or set(scores)!=set(labels):
        raise ValueError('score labels do not match declared labels')
    if abs(math.fsum(prob(v) for v in scores.values())-1)>1e-6:
        raise ValueError('scores must sum to one')
    return scores

def quantile(nonconformity,coverage):
    if not nonconformity: raise ValueError('missing calibration cases')
    p=Fraction(str(prob(coverage)))
    if not 0<p<1: raise ValueError('coverage must be strictly between zero and one')
    a=sorted(prob(x) for x in nonconformity)
    rank=math.ceil((len(a)+1)*p)
    return a[rank-1] if rank<=len(a) else 1.0

def predict_set(labels,scores,q):
    return [y for y in order(labels,scores) if 1-scores[y]<=q]

def harness(obj):
    if type(obj)!=dict or set(obj)!={'labels','coverage','calibration','test'}:
        raise ValueError('expected labels, coverage, calibration and test')
    labs=obj['labels']
    if type(labs)!=list or not 2<=len(labs)<=40 or any(type(y)!=str or not 1<=len(y)<=60 for y in labs) or len(set(labs))!=len(labs):
        raise ValueError('invalid declared labels')
    labs=sorted(labs)
    seen={}
    for split in ('calibration','test'):
        cases=obj[split]
        if type(cases)!=list or not 1<=len(cases)<=10000:
            raise ValueError('each split must have 1 to 10000 cases')
        for c in cases:
            if type(c)!=dict or set(c)!={'id','label','scores'} or type(c['id'])!=str or not 1<=len(c['id'])<=120 or c['label'] not in labs:
                raise ValueError('invalid case ID, label or fields')
            if c['id'] in seen:
                raise ValueError('case ID repeated within or across partitions')
            seen[c['id']]=split
            checked_scores(labs,c['scores'])
    q=quantile([1-c['scores'][c['label']] for c in obj['calibration']],obj['coverage'])
    test=obj['test']
    conf={y:{j:0 for j in labs} for y in labs}
    coverage=Counter()
    hist=Counter()
    rows=[]
    for c in test:
        scores=c['scores']
        prediction=order(labs,scores)[0]
        pred=predict_set(labs,scores,q)
        y=c['label']
        conf[y][prediction]+=1
        hist[str(len(pred))]+=1
        coverage[y]+=y in pred
        rows.append({'id':c['id'],'top_label':prediction,'set':pred,'included':y in pred})
    support={y:sum(conf[y].values()) for y in labs}
    f1=[2*conf[y][y]/(support[y]+sum(conf[j][y] for j in labs)) if support[y]+sum(conf[j][y] for j in labs) else 0.0 for y in labs if support[y]>0]
    return {'requested_coverage':obj['coverage'],'nonconformity_threshold':q,
            'calibration_size':len(obj['calibration']),'test_size':len(test),
            'top1_correct':sum(conf[y][y] for y in labs),'test_set_included':sum(coverage.values()),
            'mean_set_size':round(sum(len(r['set']) for r in rows)/len(rows),8),
            'macro_f1_supported_classes':round(sum(f1)/len(f1),8),
            'set_size_histogram':dict(hist),'per_label_support':support,
            'per_label_included':dict(coverage),'confusion':conf,'rows':rows}

def nums(x):
    if type(x)!=dict or set(x)!=set(FIELDS):
        raise ValueError('feature fields must match the nine glass measurements')
    z=tuple(x[k] for k in FIELDS)
    if any(type(v) not in (int,float) or not 0<=v<=100 or not math.isfinite(v) for v in z) or not 1<=z[0]<=2:
        raise ValueError('invalid refractive index or oxide weight percentage')
    return z

def avg(rows):
    return [math.fsum(c)/len(rows) for c in zip(*rows)]

def model(rows,k):
    vectors=[x for y,x in rows]
    center=avg(vectors)
    scale=[max(1e-5,math.sqrt(math.fsum((x[j]-mu)**2 for x in vectors)/len(vectors)))
           for j,mu in enumerate(center)]
    scale=[round(v,12) for v in scale]
    space=[{'label':y,'vector':[round((v-m)/s,12) for v,m,s in zip(x,center,scale)]} for y,x in rows]
    return {'format':'glassfold-v1','creator':CREATOR,'neighbors':k,'center':center,'scale':scale,'vectors':space}

def validate(w):
    if type(w)!=dict or set(w)!={'format','creator','neighbors','center','scale','vectors','calibration_threshold'}:
        raise ValueError('invalid model fields')
    if w['format']!='glassfold-v1' or w['creator']!=CREATOR or type(w['neighbors'])!=int or not 1<=w['neighbors']<=31:
        raise ValueError('invalid model metadata')
    nums(dict(zip(FIELDS,w['center'],strict=True)))
    if len(w['scale'])!=9 or any(type(v) not in (int,float) or not 1e-5<=v<=100 or not math.isfinite(v) for v in w['scale']):
        raise ValueError('invalid scaler')
    if not w['neighbors']<=len(w['vectors'])<=20000:
        raise ValueError('invalid prototype count')
    for item in w['vectors']:
        if type(item)!=dict or set(item)!={'label','vector'} or item['label'] not in LABELS or len(item['vector'])!=9 or any(type(v) not in (int,float) or abs(v)>1e8 or not math.isfinite(v) for v in item['vector']):
            raise ValueError('invalid prototype')
    prob(w['calibration_threshold'])
    return w

def dist(x,y):
    return sum((a-b)**2 for a,b in zip(x,y))

def infer(w,x):
    a=[(v-m)/s for v,m,s in zip(x,w['center'],w['scale'])]
    neighbors=sorted((dist(a,r['vector']),r['label']) for r in w['vectors'])[:w['neighbors']]
    weights={y:0.0 for y in LABELS}
    for delta,y in neighbors:
        weights[y]+=1/(1e-10+delta)
    norm=math.fsum(weights.values())
    return {y:round(v/norm,12) for y,v in weights.items()}

def predict(w,example):
    s=infer(w,nums(example))
    return {'scores':s,'top_label':order(LABELS,s)[0],
            'set':predict_set(LABELS,s,w['calibration_threshold'])}

def source(path):
    raw=Path(path).read_bytes()
    if digest(raw)!=SOURCE_SHA: raise ValueError('upstream checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        content=z.read('glass.data').decode('ascii')
    rows={}
    count=0
    for row in csv.reader(io.StringIO(content)):
        if not row: continue
        _,*fields,y=row
        if y not in LABELS or len(fields)!=9: raise ValueError('unexpected upstream row')
        x=nums(dict(zip(FIELDS,map(float,fields))))
        rows.setdefault(x,set()).add(y)
        count+=1
    if count!=214: raise ValueError('unexpected upstream count')
    return sorted(((next(iter(ys)),x) for x,ys in rows.items() if len(ys)==1),
                  key=lambda r:digest(b'glassfold/v1:'+stable(r[1])))

def train(source_file):
    rows=source(source_file)
    n=len(rows)
    a,b,c=(n*i//100 for i in (55,70,85))
    tr,dev,cal,ts=rows[:a],rows[a:b],rows[b:c],rows[c:]
    def score(w,s):
        return sum(order(LABELS,infer(w,x))[0]==y for y,x in s)
    stats={str(k):score(model(tr,k),dev) for k in (1,3,5,7,9)}
    best=max(stats,key=lambda k:(stats[k],-int(k)))
    joined=tr+dev
    w=model(joined,int(best))
    majority=min(LABELS,key=lambda y:(-sum(r[0]==y for r in joined),y))
    centers={y:avg([r['vector'] for r in w['vectors'] if r['label']==y]) for y in LABELS}
    def cases(split):
        return [{'id':digest(stable(x)),'label':y,'scores':infer(w,x)} for y,x in split]
    sample={'labels':list(LABELS),'coverage':0.90,'calibration':cases(cal),'test':cases(ts)}
    ev=harness(sample)
    w['calibration_threshold']=ev['nonconformity_threshold']
    e={**ev,'source_sha256':SOURCE_SHA,'source_rows':214,'unique_unambiguous_vectors':n,
       'fit_rows':len(tr),'dev_rows':len(dev),'selected_neighbors':int(best),'development_correct':stats,
       'test_split_sha256':digest(stable(ts)),'majority_correct':sum(y==majority for y,_ in ts),
       'centroid_correct':sum(y==min(LABELS,key=lambda j:(dist([(v-m)/s for v,m,s in zip(x,w['center'],w['scale'])],centers[j]),j)) for y,x in ts)}
    ex=dict(zip(FIELDS,ts[0][1]))
    return {'weights':w,'evaluation':e,'example':ex,'example-result':predict(w,ex),'scorecard':sample}

def main(args=None):
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    fit=s.add_parser('train'); fit.add_argument('source'); fit.add_argument('out',type=Path)
    pred=s.add_parser('predict'); pred.add_argument('example'); pred.add_argument('--weights',type=Path,default=HOME/'verified-run'/'weights.json')
    ev=s.add_parser('evaluate'); ev.add_argument('scorecard')
    a=p.parse_args(args)
    try:
        if a.cmd=='train':
            out=train(a.source)
            a.out.mkdir()
            for key,value in out.items():
                (a.out/(key+'.json')).write_bytes(stable(value))
            result={'outputs':sorted(out)}
        elif a.cmd=='predict':
            result=predict(validate(read(a.weights)),read(a.example))
        else:
            result=harness(read(a.scorecard))
        sys.stdout.write(stable(result).decode())
        return 0
    except (ValueError,TypeError,OSError,zipfile.BadZipFile) as err:
        p.exit(2,'glassfold: '+str(err)+'\n')

if __name__=='__main__':
    sys.exit(main())
