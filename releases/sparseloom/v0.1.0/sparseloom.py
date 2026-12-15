"""Fit and run portable sparse-count classifiers with explicit data-only schemas."""
import argparse, collections, csv, hashlib, io, json, math, sys, zipfile
from pathlib import Path

ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SCHEMA='sparseloom.classifier.v1'
METHODS=('bernoulli','multinomial','complement')
PIN='458957518ec4339e0fc456837a96d44419ef81ae61425a6cdf2451112f18fbaa'
MAX_BYTES=12_000_000
LIMIT=12000
def enc(x):return (json.dumps(x,allow_nan=False,sort_keys=True,indent=2)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
    if p.stat().st_size>MAX_BYTES:raise ValueError('input exceeds 12 MB')
    return p.read_bytes()
def decode(b):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON property')
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)
def fields(o,keys):
    if type(o) is not dict or set(o)!=set(keys):raise ValueError('unexpected document fields')
def width(w):
    if type(w) is not int or not 1<=w<=8192:raise ValueError('feature width must be 1–8192')
    return w
def sparse(row,w):
    if type(row) is not list or len(row)>w:raise ValueError('expected bounded sparse feature pairs')
    prior=-1; result=[]
    for x in row:
        if type(x) is not list or len(x)!=2 or any(type(v) is not int for v in x):raise ValueError('sparse pair must contain integer index and count')
        i,v=x
        if not prior<i<w or not 1<=v<=1000000:raise ValueError('sparse indices must be ordered, unique and in range; values must be positive and bounded')
        prior=i;result.append((i,v))
    return result
def label(x):
    if type(x) is not str or not 1<=len(x)<=64 or any(ord(c)<32 for c in x):raise ValueError('invalid class label')
    return x
def labeled(doc):
    fields(doc,('feature_width','rows'));w=width(doc['feature_width']);q=doc['rows']
    if type(q) is not list or not 2<=len(q)<=LIMIT:raise ValueError('invalid training row count')
    rows=[]
    for r in q:
        fields(r,('label','features'));rows.append((label(r['label']),sparse(r['features'],w)))
    return w,rows
def fit(w,rows,method,source_hash):
    if method not in METHODS:raise ValueError('unknown classifier method')
    counts=collections.Counter();feat=collections.defaultdict(collections.Counter)
    for k,r in rows:
        counts[k]+=1
        for j,n in r:feat[k][j]+=1 if method=='bernoulli' else n
    if not 2<=len(counts)<=100:raise ValueError('expected 2–100 classes')
    keys=sorted(counts)
    # Export only learned nonzero values. Consumers never load executable models.
    return {'schema':SCHEMA,'attribution':ATTR,'method':method,'feature_width':w,'labels':keys,'source_sha256':source_hash,
            'docs':{k:counts[k] for k in keys},'feature_totals':{k:[[i,v] for i,v in sorted(feat[k].items())] for k in keys}}
def validate(model):
    fields(model,('schema','attribution','method','feature_width','labels','source_sha256','docs','feature_totals'))
    w=width(model['feature_width']); m=model['method'];classes=model['labels'];pin=model['source_sha256']
    if model['schema']!=SCHEMA or model['attribution']!=ATTR or m not in METHODS:raise ValueError('invalid model identity')
    if type(pin) is not str or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):raise ValueError('invalid fitting digest')
    if type(classes) is not list or not 2<=len(classes)<=100 or classes!=sorted(set(label(k) for k in classes)):raise ValueError('malformed class order')
    d=model['docs']; z=model['feature_totals'];fields(d,classes);fields(z,classes)
    matrix={}
    for k in classes:
        if type(d[k]) is not int or not 1<=d[k]<=LIMIT:raise ValueError('invalid training count')
        row=z[k]
        if type(row) is not list or len(row)>w:raise ValueError('invalid model matrix row')
        last=-1; cs={}
        for pair in row:
            if type(pair) is not list or len(pair)!=2 or any(type(v) is not int for v in pair):raise ValueError('malformed model count')
            j,n=pair
            if not last<j<w or not 1<=n<=(d[k] if m=='bernoulli' else d[k]*1000000):raise ValueError('out-of-range fitted count')
            last=j;cs[j]=n
        matrix[k]=cs
    return w,m,classes,d,matrix
class Classifier:
    def __init__(self,model):
        self.w,self.method,self.classes,self.docs,self.matrix=validate(model)
        self.aggregate=collections.Counter()
        for row in self.matrix.values():self.aggregate.update(row)
        self.total=sum(self.aggregate.values())
        self.class_total={k:sum(row.values()) for k,row in self.matrix.items()}
        self.bias={}
        for k,n in self.docs.items():
            row=self.matrix[k]
            prior=math.log(n/sum(self.docs.values()))
            if self.method=='bernoulli':
                default=math.log1p(-1/(n+2))
                prior+=(self.w-len(row))*default+sum(math.log1p(-(v+1)/(n+2)) for v in row.values())
            self.bias[k]=prior
    def predict(self,row):
        z=sparse(row,self.w);s={}
        for k in self.classes:
            n=self.docs[k];v=self.matrix[k]
            if self.method=='bernoulli':
                score=self.bias[k]+sum(math.log((v.get(j,0)+1)/(n-v.get(j,0)+1)) for j,x in z)
            elif self.method=='multinomial':
                nrm=self.class_total[k]+self.w
                score=self.bias[k]+sum(x*math.log((v.get(j,0)+1)/nrm) for j,x in z)
            else:
                nrm=self.total-self.class_total[k]+self.w
                score=-sum(x*math.log((self.aggregate[j]-v.get(j,0)+1)/nrm) for j,x in z)
            s[k]=round(score,9)
        order=sorted(s,key=lambda k:(-s[k],-self.docs[k],k))
        return {'class':order[0],'scores':s,'winning_margin':round(s[order[0]]-s[order[1]],9)}
def benchmark_rows(p):
    raw=read(p)
    if sha(raw)!=PIN:raise ValueError('CNAE corpus SHA-256 mismatch')
    with zipfile.ZipFile(p) as z:
        rr=[i for i in z.infolist() if i.filename.lower().endswith('cnae-9.data')]
        if len(rr)!=1 or rr[0].file_size>5_000_000:raise ValueError('unexpected corpus archive')
        source=z.read(rr[0]).decode('ascii')
    out=[]
    for row in csv.reader(io.StringIO(source)):
        if not row:continue
        if len(row)!=857 or row[0] not in tuple(str(i) for i in range(1,10)):raise ValueError('invalid record dimensions or label')
        v=list(map(int,row[1:]))
        pairs=[[i,v] for i,v in enumerate(v) if v];sparse(pairs,856);out.append((row[0],pairs))
    if len(out)!=1080:raise ValueError('expected published 1080 records')
    return out
def split(r):
    groups=collections.defaultdict(list)
    for y,x in r:
        # Group all observations sharing binary support even if feature counts differ.
        g=sha(enc([j for j,n in x]));groups[g].append((y,x))
    a=[];b=[];c=[];amb=0
    for key,records in sorted(groups.items()):
        if len({y for y,x in records})>1:amb+=len(records);continue
        group=int(key[:8],16)%10
        (c if group in (0,1) else b if group in (2,3) else a).extend(records)
    return a,b,c,amb
def measure(m,r):
    c=Classifier(m); return sum(c.predict(x)['class']==y for y,x in r)
def train_benchmark(p,out):
    a,b,c,amb=split(benchmark_rows(p))
    if min(map(len,(a,b,c)))<100:raise ValueError('invalid benchmark partitions')
    canonical=sha(enc(a)); ms={m:fit(856,a,m,canonical) for m in METHODS}
    dev={m:measure(w,b) for m,w in ms.items()}
    choice=max(METHODS,key=lambda k:dev[k]);w=ms[choice]
    maj=min(w['labels'],key=lambda k:(-w['docs'][k],k))
    metrics={'sha256_source':PIN,'train_records':len(a),'development_records':len(b),'heldout_records':len(c),
             'excluded_conflicting_group_records':amb,'development_correct':dev,'selected':choice,
             'heldout_correct':measure(w,c),'heldout_majority_correct':sum(y==maj for y,x in c),'heldout_sha256':sha(enc(c))}
    fixture={'rows':[x for y,x in c[:4]]};m=Classifier(w);r={'predictions':[m.predict(x) for x in fixture['rows']]}
    out.mkdir()
    for n,x in [('weights',w),('evaluation',metrics),('fixture',fixture),('fixture-result',r)]: (out/(n+'.json')).write_bytes(enc(x))
    return metrics
def cli():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('fit');a.add_argument('dataset',type=Path);a.add_argument('weights_out',type=Path);a.add_argument('--method',choices=METHODS,default='multinomial')
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path);a.add_argument('--pin')
    a=s.add_parser('benchmark');a.add_argument('dataset_zip',type=Path);a.add_argument('out',type=Path)
    x=p.parse_args()
    try:
        if x.cmd=='fit':
            raw=read(x.dataset);d=decode(raw);w,rows=labeled(d);m=fit(w,rows,x.method,sha(raw))
            with x.weights_out.open('xb') as output:output.write(enc(m))
            q={'trained_records':len(rows),'classes':m['labels'],'weight_sha256':sha(enc(m))}
        elif x.cmd=='benchmark':q=train_benchmark(x.dataset_zip,x.out)
        else:
            raw=read(x.weights)
            if x.pin and sha(raw)!=x.pin:raise ValueError('weight SHA-256 mismatch')
            z=decode(read(x.batch));fields(z,('rows',))
            if type(z['rows']) is not list or not 1<=len(z['rows'])<=2000:raise ValueError('invalid prediction row count')
            c=Classifier(decode(raw));q={'predictions':[c.predict(r) for r in z['rows']]}
        sys.stdout.buffer.write(enc(q));return 0
    except (ValueError,TypeError,KeyError,OverflowError,OSError,zipfile.BadZipFile,csv.Error) as e:print(f'SparseLoom: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(cli())
