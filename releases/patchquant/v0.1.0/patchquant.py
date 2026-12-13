"""PatchQuant: offline integer model compiler and parity auditor."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import Counter
from pathlib import Path
import zipfile

CREDIT = 'Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
DATA_SHA = 'db4297f9a7d6acfe63495452118bdeff9c0d0eab14c75bd0ee7678f79f488914'
LABELS = ('BRICKFACE','CEMENT','FOLIAGE','GRASS','PATH','SKY','WINDOW')
FIELDS = tuple('short-line-density-5 short-line-density-2 vedge-mean vedge-sd hedge-mean hedge-sd intensity-mean rawred-mean rawblue-mean rawgreen-mean exred-mean exblue-mean exgreen-mean value-mean saturation-mean hue-mean'.split())
HERE = Path(__file__).resolve().parent
BOUND = 8

def encode(x):
    return (json.dumps(x, allow_nan=False, sort_keys=True, indent=2) + '\n').encode()

def load_json(path):
    def strict(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate JSON field')
            result[key] = value
        return result
    return json.loads(Path(path).read_text(encoding='utf8'), object_pairs_hook=strict)

def number(v):
    if type(v) not in (int, float) or not math.isfinite(v) or abs(v) > 1e8:
        raise ValueError('expected finite number of magnitude at most 1e8')
    return v

def fit_scaler(xs):
    means = [math.fsum(col) / len(xs) for col in zip(*xs)]
    scales = [max(1e-6, math.sqrt(math.fsum((v - m)**2 for v in col) / len(xs)))
              for m, col in zip(means, zip(*xs))]
    return [round(m,12) for m in means], [round(s,12) for s in scales]

def transform(xs, means, scales):
    return tuple(max(-BOUND, min(BOUND, (math.asinh(number(v)) - m) / s))
                 for v, m, s in zip(xs, means, scales))

def distance(a,b):
    return sum((x-y)**2 for x,y in zip(a,b))

def avg(p):
    return tuple(round(math.fsum(c)/len(p),12) for c in zip(*p))

def prototypes(points, k):
    centers = [avg(points)]
    while len(centers) < k:
        centers.append(max(points, key=lambda p: min(distance(p,c) for c in centers)))
    for _ in range(20):
        buckets = [[] for c in centers]
        for p in points:
            buckets[min(range(k),key=lambda j:distance(p,centers[j]))].append(p)
        nxt = [avg(b) if b else c for b,c in zip(buckets,centers)]
        if nxt == centers:
            break
        centers = nxt
    return [list(c) for c in centers]

def fit(rows,k):
    means, scales = fit_scaler([tuple(map(math.asinh,x)) for _,x in rows])
    groups = {y:[] for y in LABELS}
    for y,x in rows:
        groups[y].append(transform(x,means,scales))
    return {'format':'patchquant-float-v1','creator':CREDIT,'fields':list(FIELDS),
            'means':means,'scales':scales,
            'class_centers':{y:prototypes(x,k) for y,x in groups.items()}}

def validate(w):
    if not isinstance(w,dict) or set(w) != {'format','creator','fields','means','scales','class_centers'}:
        raise ValueError('invalid weights schema')
    if w['format']!='patchquant-float-v1' or w['creator']!=CREDIT or w['fields']!=list(FIELDS):
        raise ValueError('invalid weights metadata')
    for key in ('means','scales'):
        if type(w[key]) is not list or len(w[key]) != len(FIELDS):
            raise ValueError('invalid scaler dimension')
        for v in w[key]:
            number(v)
            if key=='scales' and not 1e-6 <= v <= 1e8:
                raise ValueError('invalid positive scale')
    d=w['class_centers']
    if type(d) is not dict or set(d)!=set(LABELS):
        raise ValueError('invalid labels')
    for group in d.values():
        if not isinstance(group,list) or not 1 <= len(group)<=8:
            raise ValueError('invalid prototype count')
        for c in group:
            if type(c) is not list or len(c)!=len(FIELDS) or any(abs(number(v))>BOUND for v in c):
                raise ValueError('invalid prototype')
    return w

def quant(v, qmax):
    return max(-qmax,min(qmax,round(v*qmax/BOUND)))

def compile_model(w,bits):
    validate(w)
    if bits not in (4,6,8):
        raise ValueError('bits must be 4, 6 or 8')
    qmax = (1 << (bits-1))-1
    return {'format':'patchquant-int-v1','bits':bits,'creator':CREDIT,
            'fields':w['fields'],'means':w['means'],'scales':w['scales'],'qmax':qmax,
            'prototype_ints':{y:[[quant(v,qmax) for v in p] for p in w['class_centers'][y]] for y in LABELS},
            'max_squared_integer_distance':len(FIELDS)*(2*qmax)**2}

def run_integer(q, example):
    keys = {'format','bits','creator','fields','means','scales','qmax','prototype_ints','max_squared_integer_distance'}
    if type(q) is not dict or set(q)!=keys or q.get('format')!='patchquant-int-v1':
        raise ValueError('invalid compiled schema')
    bits=q['bits']
    if type(bits) is not int or bits not in (4,6,8):
        raise ValueError('invalid compiled bit width')
    limit=(1<<(bits-1))-1
    if q['qmax']!=limit or q['max_squared_integer_distance']!=len(FIELDS)*(2*limit)**2:
        raise ValueError('invalid integer bound metadata')
    centers=q['prototype_ints']
    if type(centers) is not dict or set(centers)!=set(LABELS):
        raise ValueError('invalid integer label schema')
    for group in centers.values():
        if type(group) is not list or not 1<=len(group)<=8:
            raise ValueError('invalid integer prototype count')
        if any(type(row) is not list or len(row)!=len(FIELDS) or any(type(v) is not int or abs(v)>limit for v in row) for row in group):
            raise ValueError('invalid integer prototype value')
    validate({'format':'patchquant-float-v1','creator':q['creator'],'fields':q['fields'],
              'means':q['means'],'scales':q['scales'],
              'class_centers':{y:[[0]*len(FIELDS)] for y in LABELS}})
    x=transform(features(example),q['means'],q['scales'])
    return {'integer_label':nearest(tuple(quant(v,limit) for v in x),centers),'bits':bits}

def features(x):
    if not isinstance(x,dict) or set(x)!=set(FIELDS):
        raise ValueError('feature keys must match exactly')
    return tuple(number(x[k]) for k in FIELDS)

def nearest(x,groups):
    return min(LABELS,key=lambda y:min(distance(x,c) for c in groups[y]))

def predict(w, example, bits=8):
    x=transform(features(example),w['means'],w['scales'])
    q=compile_model(w,bits)
    return {'float_label':nearest(x,w['class_centers']),
            'integer_label':nearest(tuple(quant(v,q['qmax']) for v in x),q['prototype_ints']),
            'bits':bits}

def audit(w, cases, bits=8):
    if type(cases) is not list or not 1 <= len(cases)<=10000:
        raise ValueError('audit expects 1 to 10000 cases')
    q=compile_model(w,bits)
    result=[]
    for i,c in enumerate(cases):
        if type(c) is not dict or set(c) not in ({'features'},{'features','label'}):
            raise ValueError('invalid case schema')
        if 'label' in c and c['label'] not in LABELS:
            raise ValueError('invalid reference label')
        x=transform(features(c['features']),w['means'],w['scales'])
        f=nearest(x,w['class_centers'])
        z=nearest(tuple(quant(v,q['qmax']) for v in x),q['prototype_ints'])
        result.append({'row':i+1,'float_label':f,'integer_label':z,'agrees':f==z,
                       **({'reference':c['label']} if 'label' in c else {})})
    return {'rows':len(result),'bits':bits,'agreement':sum(r['agrees'] for r in result),
            'cases':result}

def read_source(path):
    blob=Path(path).read_bytes()
    if hashlib.sha256(blob).hexdigest()!=DATA_SHA:
        raise ValueError('unexpected source checksum')
    def parse(b):
        rows=[]
        for line in csv.reader(io.StringIO(b.decode('ascii'))):
            if not line or line[0].startswith((';;;','REGION-CENTROID')):
                continue
            y,*values=line
            if y not in LABELS or len(values)!=19:
                raise ValueError('invalid upstream row')
            rows.append((y,tuple(number(float(x)) for x in values[3:])))
        return rows
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        tr,te=[parse(z.read(n)) for n in ('segmentation.data','segmentation.test')]
    if (len(tr),len(te))!=(210,2100):
        raise ValueError('unexpected source partition counts')
    return tr,te

def train(path):
    tr,te=read_source(path)
    # Freeze group split within UCI train only; exclude every feature key shared with train from test.
    prepared={}
    for y,x in tr:
        prepared.setdefault(x,set()).add(y)
    fit_rows=[]
    dev=[]
    for y in LABELS:
        rows=[(y,x) for x,ys in prepared.items() if ys=={y}]
        for i,item in enumerate(rows):
            (dev if i%5==0 else fit_rows).append(item)
    def score(w,rs):
        return sum(nearest(transform(x,w['means'],w['scales']),w['class_centers'])==y for y,x in rs)
    dev_scores={str(k):score(fit(fit_rows,k),dev) for k in (2,4,6,8)}
    chosen=max(dev_scores,key=lambda k:(dev_scores[k],-int(k)))
    final_rows=fit_rows+dev
    w=fit(final_rows,int(chosen))
    baseline=fit(final_rows,1)
    te=[(y,x) for y,x in te if x not in prepared]
    b={}
    for bits in (4,6,8):
        result=audit(w,[{'features':dict(zip(FIELDS,x)),'label':y} for y,x in te],bits)
        b[str(bits)]={'correct':sum(r['reference']==r['integer_label'] for r in result['cases']),
                      'agree_with_float':result['agreement'],
                      'confusion':{y:{z:sum(r['reference']==y and r['integer_label']==z
                                           for r in result['cases']) for z in LABELS} for y in LABELS},
                      'integer_storage_bytes_lower_bound':len(LABELS)*int(chosen)*len(FIELDS)}
    evaluation={'source_sha256':DATA_SHA,'source_train_rows':210,'source_test_rows':2100,'fit_rows':len(fit_rows),
                'dev_rows':len(dev),'test_rows':len(te),'test_training_overlaps_removed':2100-len(te),
                'dev_correct':dev_scores,'k':int(chosen),'float_correct':score(w,te),
                'one_centroid_correct':score(baseline,te),'majority_correct':sum(y==Counter(y0 for y0,_ in final_rows).most_common(1)[0][0] for y,_ in te),
                'tested_bit_widths':b,'test_partition_sha256':hashlib.sha256(encode(te)).hexdigest()}
    return w,evaluation,dict(zip(FIELDS,te[0][1]))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='cmd',required=True)
    for name in ('predict','audit','compile'):
        q=s.add_parser(name)
        q.add_argument('--weights',type=Path,default=HERE/'verified-run'/'weights.json')
        q.add_argument('--bits',type=int,choices=(4,6,8),default=8)
        if name!='compile':
            q.add_argument('input')
    q=s.add_parser('run-int')
    q.add_argument('compiled')
    q.add_argument('input')
    q=s.add_parser('train')
    q.add_argument('source')
    q.add_argument('out',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='train':
            w,ev,ex=train(a.source)
            a.out.mkdir(parents=True,exist_ok=True)
            for n,v in [('weights',w),('evaluation',ev),('example',ex),('example-result',predict(w,ex)),('int8',compile_model(w,8))]:
                path=a.out/(n+'.json')
                with path.open('xb') as handle:
                    handle.write(encode(v))
            print(encode({'written':5,'test_rows':ev['test_rows']}).decode(),end='')
            return
        if a.cmd=='run-int':
            print(encode(run_integer(load_json(a.compiled),load_json(a.input))).decode(),end='')
            return
        w=validate(load_json(a.weights))
        obj=compile_model(w,a.bits) if a.cmd=='compile' else (predict(w,load_json(a.input),a.bits) if a.cmd=='predict' else audit(w,load_json(a.input),a.bits))
        print(encode(obj).decode(),end='')
    except (ValueError, OSError, zipfile.BadZipFile,TypeError) as e:
        p.exit(2,'patchquant: '+str(e)+'\n')

if __name__=='__main__':
    main()
