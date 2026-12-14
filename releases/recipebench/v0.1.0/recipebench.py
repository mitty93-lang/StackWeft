"""Select and export a small binary tabular classifier under a fixed trial budget."""
import argparse,csv,hashlib,io,json,math,statistics,zipfile,sys
from pathlib import Path
F=('Fresh','Milk','Grocery','Frozen','Detergents_Paper','Delicassen')
SHA='647e6a61683ed23f48c7b04e1e2be78835eca8758b32267603fc42a1479dbfb8'
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
RECIPES=[(shape,v) for shape in ('log','logshare','raw') for v in (0.25,1,4)]
def dump(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def vector(x,kind):
    if type(x) is not list or len(x)!=len(F) or any(type(n) is not int or not 0<=n<=10**9 for n in x):raise ValueError('expected six integer spending totals')
    if kind=='raw':return [v/10000 for v in x]
    if kind=='log':return list(map(math.log1p,x))
    if kind=='logshare':
        tot=sum(x)+len(x)
        return [math.log((v+1)/tot) for v in x]
    raise ValueError('unknown feature transform')
def fit(rows,kind,floor):
    groups={i:[vector(x,kind) for y,x in rows if y==i] for i in (1,2)}
    if any(not g for g in groups.values()):raise ValueError('missing training class')
    cols=list(zip(*[v for g in groups.values() for v in g]))
    global_var=[statistics.pvariance(c) for c in cols]
    return {'schema':'recipebench-gaussian-v1','creator':CREDIT,'transform':kind,'floor_strength':floor,
            'classes':{str(y):{'mean':[statistics.fmean(c) for c in zip(*g)],'var':[max(1e-9,statistics.pvariance(c),f*floor) for c,f in zip(zip(*g),global_var)],'prior':len(g)/len(rows)} for y,g in groups.items()}}
def predict(w,x):
    v=vector(x,w['transform'])
    s={int(y):math.log(c['prior'])-.5*math.fsum(math.log(vv)+(n-m)**2/vv for n,m,vv in zip(v,c['mean'],c['var'])) for y,c in w['classes'].items()}
    return max((1,2),key=lambda y:(s[y],-y))
def score(w,rows):
    return sum(predict(w,x)==y for y,x in rows)
def load_source(path):
    b=Path(path).read_bytes()
    if sha(b)!=SHA:raise ValueError('source checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        t=z.read('Wholesale customers data.csv').decode('ascii')
    parts=read_csv(t)
    if [len(parts[i]) for i in (1,2,3)]!=[77,47,316]:raise ValueError('unexpected split counts')
    return parts
def read_csv(t):
    parts={1:[],2:[],3:[]}
    seen=set()
    reader=csv.DictReader(io.StringIO(t))
    if not reader.fieldnames or set(reader.fieldnames)!={'Channel','Region',*F} or len(reader.fieldnames)!=8:
        raise ValueError('CSV header must contain the eight unique named fields')
    for q in reader:
        if None in q or len(seen)>=50000:raise ValueError('unexpected columns or row limit exceeded')
        y,g=int(q['Channel']),int(q['Region']);x=[int(q[k]) for k in F]
        if y not in (1,2) or g not in parts:raise ValueError('invalid data')
        vector(x,'raw')
        if tuple(x) in seen:raise ValueError('duplicate spending vector')
        seen.add(tuple(x));parts[g].append([y,x])
    if any(len(rows)<2 or {y for y,_ in rows}!={1,2} for rows in parts.values()):raise ValueError('each partition needs both labels')
    return parts
def train(path,budget,custom=False):
    raw=Path(path).read_bytes()
    parts=read_csv(raw.decode('utf-8-sig')) if custom else load_source(path)
    test=parts[1]
    trials=[]
    for kind,floor in RECIPES[:budget]:
        n=score(fit(parts[3],kind,floor),parts[2])+score(fit(parts[2],kind,floor),parts[3])
        trials.append(dict(transform=kind,floor=floor,validation_correct=n))
    winner=max(trials,key=lambda q:q['validation_correct'])
    w=fit(parts[2]+parts[3],winner['transform'],winner['floor'])
    base=fit(parts[2]+parts[3],'raw',.25)
    majority=max((1,2),key=lambda k:(sum(y==k for y,_ in parts[2]+parts[3]),-k))
    e=dict(source_sha256=sha(raw),budget=budget,trials=trials,selected=winner,held_out_region=1,train_rows=len(parts[2])+len(parts[3]),test_rows=len(test),test_sha256=sha(dump(test)),correct=score(w,test),raw_baseline_correct=score(base,test),majority_correct=sum(y==majority for y,_ in test))
    x=test[0][1]
    return {'weights':w,'evaluation':e,'example':x,'example-result':{'channel':predict(w,x)}}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('destination',type=Path);t.add_argument('--budget',type=int,choices=range(1,10),default=9)
    c=s.add_parser('train-csv');c.add_argument('source');c.add_argument('destination',type=Path);c.add_argument('--budget',type=int,choices=range(1,10),default=9)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('input',type=Path)
    q=p.parse_args()
    try:
        if q.cmd in ('train','train-csv'):
            rows=train(q.source,q.budget,q.cmd=='train-csv');q.destination.mkdir()
            for k,v in rows.items():(q.destination/(k+'.json')).write_bytes(dump(v))
        else:sys.stdout.write(dump({'channel':predict(json.loads(q.weights.read_bytes()),json.loads(q.input.read_bytes()))}).decode())
    except (ValueError,KeyError,TypeError,OSError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
