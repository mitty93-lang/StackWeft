"""Train or replay a next-interval usage estimate from a normalized meter file."""
import argparse
import hashlib
import io
import json
import math
import statistics
from pathlib import Path
import zipfile
from meterintake import ingest

SHA='d82d28b33780ff1582507fcf08ae764ff648af459d58234370c551e62aadeaef'
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
LAGS=(1,2,4,96,192,672)
N=13

def dump(a):
    return (json.dumps(a,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def features(rec):
    if type(rec) is not dict or set(rec)!={'slot','weekday','lag_kwh'}:
        raise ValueError('invalid forecast input schema')
    s,d,x=rec['slot'],rec['weekday'],rec['lag_kwh']
    if type(s) is not int or not 0<=s<96 or type(d) is not int or not 0<=d<7 or type(x) is not list or len(x)!=6 or any(type(t) not in (int,float) or not 0<=t<=1e6 for t in x):
        raise ValueError('invalid slot, weekday, or six lag readings')
    a=2*math.pi*s/96
    return [1,*[v/100 for v in x],math.sin(a),math.cos(a),math.sin(2*a),math.cos(2*a),float(d<5),float(d==6)]

def dot(x,w):
    return math.fsum(a*b for a,b in zip(x,w))

def predict(w,rec):
    if type(w) is not dict or w.get('creator')!=CREDIT or w.get('format')!='meterintake-ridge-v1' or len(w.get('coefficients',[]))!=N:
        raise ValueError('invalid model')
    if any(type(t) not in (int,float) or not -1e8<=t<=1e8 for t in w['coefficients']):
        raise ValueError('invalid coefficient')
    return {'estimated_kwh':round(max(0,dot(features(rec),w['coefficients'])),8)}

def fit(xs,ys,lam):
    a=[[math.fsum(v[i]*v[j] for v in xs)+(lam if i==j and i else 0) for j in range(N)]+[math.fsum(v[i]*y for v,y in zip(xs,ys))] for i in range(N)]
    for j in range(N):
        i=max(range(j,N),key=lambda k:abs(a[k][j]))
        a[j],a[i]=a[i],a[j]
        d=a[j][j]
        if abs(d)<1e-12: raise ValueError('singular fit')
        a[j]=[x/d for x in a[j]]
        for k in range(N):
            if k!=j:
                d=a[k][j]
                a[k]=[x-d*y for x,y in zip(a[k],a[j])]
    return [round(a[i][-1],12) for i in range(N)]

def prepare(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SHA: raise ValueError('upstream SHA mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=list(ingest(io.StringIO(z.read('Steel_industry_data.csv').decode('utf-8-sig')),True))
    if len(rows)!=35040 or any(g for _,_,g in rows): raise ValueError('incomplete archive')
    out=[]
    for i in range(max(LAGS),len(rows)):
        t,y,_=rows[i]
        r={'slot':t.hour*4+t.minute//15,'weekday':t.weekday(),'lag_kwh':[rows[i-k][1] for k in LAGS]}
        out.append((t.isoformat(),r,features(r),y))
    return out

def loss(pred,rows):
    return round(math.fsum(abs(v-r[3]) for v,r in zip(pred,rows))/len(rows),8)

def train(path):
    rows=prepare(path)
    masks=[[r for r in rows if r[0][:10]<"2018-09-01"],[r for r in rows if "2018-09-01"<=r[0][:10]<"2018-11-01"],[r for r in rows if r[0][:10]>="2018-11-01"]]
    tr,va,te=masks
    def fit_rows(r,lam):return fit([x[2] for x in r],[x[3] for x in r],lam)
    def apply(w,r): return [max(0,dot(x[2],w)) for x in r]
    lambdas=(0.1,1.0,10.0,100.0)
    rs={str(l):loss(apply(fit_rows(tr,l),va),va) for l in lambdas}
    selected=min(lambdas,key=lambda l:(rs[str(l)],l))
    final=tr+va
    w={'format':'meterintake-ridge-v1','creator':CREDIT,'lambda':selected,'coefficients':fit_rows(final,selected),'lags_intervals':list(LAGS)}
    b=[r[1]['lag_kwh'][0] for r in te]
    prev_week=[r[1]['lag_kwh'][-1] for r in te]
    pooled=statistics.median(r[3] for r in final)
    ev={'source_sha256':SHA,'split_bounds':[{'rows':len(r),'first':r[0][0],'last':r[-1][0]} for r in masks],
        'test_split_sha256':hashlib.sha256(dump([(r[0],r[1],r[3]) for r in te])).hexdigest(),
        'rmse_kwh':round(math.sqrt(math.fsum((v-r[3])**2 for v,r in zip(apply(w['coefficients'],te),te))/len(te)),8),
        'mae_kwh':{'ridge':loss(apply(w['coefficients'],te),te),'last_interval':loss(b,te),'previous_week':loss(prev_week,te),'training_median':loss([pooled]*len(te),te)},'validation_mae_kwh':rs}
    x=te[0][1]
    return {'weights':w,'evaluation':ev,'example':x,'example-result':predict(w,x)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    s=p.add_subparsers(dest='action',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out',type=Path)
    q=s.add_parser('predict');q.add_argument('input',type=Path);q.add_argument('--method',choices=('persistence','ridge'),default='persistence');q.add_argument('--weights',type=Path,default=Path(__file__).resolve().parent/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.action=='train':
            results=train(a.source)
            a.out.mkdir()
            for k,v in results.items():(a.out/(k+'.json')).write_bytes(dump(v))
        else:
            x=json.loads(a.input.read_bytes())
            features(x)
            result=predict(json.loads(a.weights.read_bytes()),x) if a.method=='ridge' else {'estimated_kwh':x['lag_kwh'][0]}
            print(dump(result).decode(),end='')
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')

if __name__=='__main__':main()
