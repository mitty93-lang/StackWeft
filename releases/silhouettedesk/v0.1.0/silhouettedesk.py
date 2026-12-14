"""Review saved optical silhouette measurements, entirely offline."""
import argparse,collections,hashlib,io,json,math,statistics,sys,zipfile
from pathlib import Path

PIN='66ca807d5be5e3403cf035a579e85113880c3019d6cde825670deff05a4a71e0'
LABELS=('bus','opel','saab','van')
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
def encode(x):
    return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def vector(x):
    if type(x) is not list or len(x)!=18 or any(type(v) is not int or not -4000<=v<=4000 for v in x):
        raise ValueError('expected exactly 18 integer shape features in archive order')
    return x
def validate(w):
    if type(w) is not dict or set(w)!={'creator','format','k','samples','iqr','mins','maxs','warn_margin'} or w['creator']!=CREDIT or w['format']!='silhouettedesk-v1' or type(w['k']) is not int or w['k'] not in (1,3,5,9,15) or type(w['samples']) is not list or not w['k']<=len(w['samples'])<=2000:
        raise ValueError('invalid weights')
    for x in ('iqr','mins','maxs'):vector(w[x])
    if any(x<=0 for x in w['iqr']) or any(a>b for a,b in zip(w['mins'],w['maxs'])):raise ValueError('invalid ranges')
    if type(w['warn_margin']) not in (int,float) or not 0<=w['warn_margin']<=1:raise ValueError('invalid review threshold')
    for row in w['samples']:
        if type(row) is not list or len(row)!=2 or row[0] not in LABELS:raise ValueError('invalid exported reference')
        vector(row[1])
    return w
def fit(rs,k):
    xs=[x for _,x in rs]
    cols=[sorted(x) for x in zip(*xs)]
    return dict(creator=CREDIT,format='silhouettedesk-v1',k=k,samples=rs,
        iqr=[max(1,c[3*len(c)//4]-c[len(c)//4]) for c in cols],
        mins=[c[0] for c in cols],maxs=[c[-1] for c in cols],warn_margin=.20)
def distance(a,b,scale):
    return sum(((x-y)/s)**2 for x,y,s in zip(a,b,scale))
def scores(w,x,k=None):
    k=w['k'] if k is None else k
    all_neighbors=sorted((distance(x,t,w['iqr']),y) for y,t in w['samples'])
    d=all_neighbors[:k]
    v={y:0.0 for y in LABELS}
    for loss,y in d:v[y]+=1/(0.01+loss)
    closest={y:next(d for d,j in all_neighbors if j==y) for y in LABELS}
    r=sorted(LABELS,key=lambda y:(-v[y],closest[y],y))
    gap=max(0,1-closest[r[0]]/(0.01+closest[r[1]]))
    return r,gap
def predict(w,x):
    x=vector(x)
    r,m=scores(w,x)
    outside=[i+1 for i,(a,v,b) in enumerate(zip(w['mins'],x,w['maxs'])) if not a<=v<=b]
    review=[]
    if outside:review.append('outside_training_range')
    if m<w['warn_margin']:review.append('near_competing_shape')
    return dict(candidate=r[0],runner_up=r[1],outside_features=outside,review=review,margin=round(m,8))
def read(path):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('repeated JSON key')
            d[k]=v
        return d
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique)
def batch(w,q):
    if type(q) is not list or not 1<=len(q)<=10000:raise ValueError('batch must have 1 to 10000 measurement rows')
    seen=set();out=[]
    for row in q:
        if type(row) is not dict or set(row) not in ({'item','features'},{'item','features','reference'}) or type(row['item']) is not str or not 1<=len(row['item'])<=120 or row['item'] in seen or 'reference' in row and row['reference'] not in LABELS:
            raise ValueError('invalid or repeated item ID, features or reference label')
        seen.add(row['item'])
        out.append({'item':row['item'],**predict(w,row['features']),**({'reference':row['reference']} if 'reference' in row else {})})
    return dict(rows=out,reviewed=sum(bool(x['review']) for x in out),cases=len(out))
def load_archive(path):
    b=Path(path).read_bytes()
    if sha(b)!=PIN:raise ValueError('upstream checksum mismatch')
    seen=set();parts=[];counts=[]
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for tag in 'abcdefghi':
            q=[]
            src=z.read('xa'+tag+'.dat').decode('ascii').splitlines()
            n=0
            for line in src:
                if not line.strip():continue
                *x,y=line.split()
                v=vector(list(map(int,x)))
                if y not in LABELS:raise ValueError('unexpected upstream class')
                key=tuple(v);n+=1
                if key in seen:continue
                seen.add(key);q.append([y,v])
            parts.append(q);counts.append(n)
    return parts,counts
def train(path):
    p,original=load_archive(path)
    tr=sum(p[:5],[]);dev=sum(p[5:7],[]);te=sum(p[7:],[])
    w=fit(tr,1)
    candidates=(1,3,5,9,15)
    d={str(k):sum(scores(w,x,k)[0][0]==y for y,x in dev) for k in candidates}
    winner=max(candidates,key=lambda k:(d[str(k)],-k))
    finals=tr+dev
    w=fit(finals,winner)
    centers={k:[statistics.mean(c) for c in zip(*[x for y,x in finals if k==y])] for k in LABELS}
    majority=min(LABELS,key=lambda k:(-sum(y==k for y,_ in finals),k))
    labels=[predict(w,x) for _,x in te]
    ev=dict(source_sha256=PIN,archive_counts=original,unique_counts=[len(k) for k in p],train_rows=len(tr),dev_rows=len(dev),test_rows=len(te),
        final_training_rows=len(finals),chosen_neighbors=winner,dev_correct=d,
        held_out_correct=sum(r['candidate']==y for r,(y,_) in zip(labels,te)),
        centroid_correct=sum(y==min(LABELS,key=lambda z:(distance(x,centers[z],w['iqr']),z)) for y,x in te),
        majority_correct=sum(y==majority for y,_ in te),
        one_neighbor_correct=sum(y==scores(w,x,1)[0][0] for y,x in te),
        review_rows=sum(bool(r['review']) for r in labels),
        confusion={y:{z:sum(r['candidate']==z and label==y for r,(label,_) in zip(labels,te)) for z in LABELS} for y in LABELS},
        test_split_sha256=sha(encode(te)))
    ex=[{'item':'holdout-'+str(i+1),'features':x,'reference':y} for i,(y,x) in enumerate(te[:5])]
    return {'weights':w,'evaluation':ev,'example':ex,'example-result':batch(w,ex)}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out',type=Path)
    a=s.add_parser('audit');a.add_argument('input',type=Path);a.add_argument('--weights',type=Path,default=Path(__file__).resolve().parent/'verified-run/weights.json')
    q=p.parse_args()
    try:
        if q.action=='train':
            o=train(q.source);q.out.mkdir()
            for n,v in o.items():(q.out/(n+'.json')).write_bytes(encode(v))
        else:sys.stdout.write(encode(batch(validate(read(q.weights)),read(q.input))).decode())
    except (ValueError,TypeError,OSError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
