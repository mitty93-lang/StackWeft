"""Offline audit of recorded SCITOS G5 ultrasound traces."""
import argparse,collections,csv,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
ARCHIVE="7c1a3838be678585570fa7fa675217ee626b3aa277bb187dde627418b5e95ed2"
DATA="6e9728dedef8b35e31ba0be11aea85aa53bd248ab33652777df81b95a4cc8c00"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
N=24
LABEL_MAP={"Move-Forward":"forward_pattern","Slight-Right-Turn":"small_right_pattern","Sharp-Right-Turn":"sharp_right_pattern","Slight-Left-Turn":"small_left_pattern"}
LABELS=sorted(LABEL_MAP.values())
def canon(v):
    if isinstance(v,dict):return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(t,need_label=False):
    out=[]
    rr=csv.reader(io.StringIO(t),strict=True)
    for i,v in enumerate(rr,1):
        if not any(v):continue
        if len(v) not in (N,N+1) or (need_label and len(v)!=N+1):raise ValueError(f"expected 24 channels at line {i}")
        xs=tuple(float(x) for x in v[:N])
        if not all(math.isfinite(x) and x>=0 for x in xs):raise ValueError(f"invalid channel range at line {i}")
        y=LABEL_MAP.get(v[-1].strip()) if len(v)==N+1 else None
        if len(v)==N+1 and y is None:raise ValueError(f"unknown reference class at line {i}")
        out.append((i,xs,y))
    if not out:raise ValueError("no sensor records")
    return out
def load_source(b):
    if sha(b)!=ARCHIVE:raise ValueError("wrong pinned UCI archive")
    with zipfile.ZipFile(io.BytesIO(b)) as z:t=z.read("sensor_readings_24.data")
    if sha(t)!=DATA:raise ValueError("wrong pinned raw reading bytes")
    return parse(t.decode("ascii"),True)
def uniq(r,seen):
    return [v for v in r if v[1] not in seen]
def counts(rows):
    c=collections.Counter(v[2] for v in rows)
    return [c[y] for y in LABELS]
def tree(rows,depth,leaf):
    c=counts(rows); n=len(rows)
    if depth==0 or n<2*leaf or max(c)==n:return c
    best=None
    lookup={y:i for i,y in enumerate(LABELS)}
    for feature in range(N):
        s=sorted(rows,key=lambda r:r[1][feature])
        left=[0]*len(LABELS); right=c[:]
        for a in range(n-1):
            v=lookup[s[a][2]];left[v]+=1;right[v]-=1;k=a+1
            lo=s[a][1][feature];hi=s[k][1][feature]
            if k<leaf or n-k<leaf or lo==hi:continue
            merit=sum(v*v for v in left)/k+sum(v*v for v in right)/(n-k)
            if best is None or merit>best[0]:best=(merit,feature,lo,k,s)
    if best is None or best[0]<=sum(v*v for v in c)/n+1e-12:return c
    _,i,t,k,s=best
    return [i,t,tree(s[:k],depth-1,leaf),tree(s[k:],depth-1,leaf)]
def decide(t,x):
    while isinstance(t[2],list):
        i,q,a,b=t;t=a if x[i]<=q else b
    return sorted(zip(t,LABELS),key=lambda v:(-v[0],v[1]))
def centroid(rows):
    sig=[statistics.pvariance(v) or 1. for v in zip(*(x for _,x,_ in rows))]
    per={y:[statistics.mean(v) for v in zip(*(x for _,x,z in rows if z==y))] for y in LABELS}
    return lambda x:min(per,key=lambda y:(math.fsum((a-b)**2/q for a,b,q in zip(x,per[y],sig)),y))
def score(rows,p):
    c={i:{j:0 for j in LABELS} for i in LABELS}
    for _,x,y in rows:c[y][p(x)]+=1
    def f(y):
        d=sum(c[y].values())+sum(c[z][y] for z in LABELS)
        return 2*c[y][y]/d if d else 0.
    return {"records":len(rows),"correct":sum(c[y][y] for y in LABELS),"macro_f1":round(statistics.mean(f(y) for y in LABELS),8),"confusion":c}
def train(r):
    if len(r)!=5456:raise ValueError("wrong number of official archive records")
    a=r[:3200];vr=r[3320:4200];tr=r[4320:]
    v=uniq(vr,{x for _,x,_ in a})
    t=uniq(tr,{x for _,x,_ in a+v})
    if not all(set(o[2] for o in k)==set(LABELS) for k in (a,v,t)):raise ValueError("one source-order split is missing a class")
    trials=[]
    for depth,leaf in ((4,32),(7,24),(10,16),(12,12)):
        root=tree(a,depth,leaf); p=score(v,lambda x:decide(root,x)[0][1])
        trials.append({"depth":depth,"leaf":leaf,"macro_f1":p["macro_f1"],"correct":p["correct"]})
    best=max(trials,key=lambda q:(q["macro_f1"],q["correct"],-q["depth"]))
    train=a+v; root=tree(train,best["depth"],best["leaf"]);cm=centroid(train)
    mu=sorted(zip(counts(train),LABELS),key=lambda x:(-x[0],x[1]))[0][1]
    def split(ra):
        return {"records":len(ra),"first":ra[0][0],"last":ra[-1][0],"rowsha":sha(("".join(j([i,x,y]) for i,x,y in ra)).encode())}
    e={"raw_records":len(r),"embargo_records":240,"validation_exact_overlap_removed":len(vr)-len(v),"holdout_exact_overlap_removed":len(tr)-len(t),"selected":best,
       "development_trials":trials,"fit_records":len(train),"splits":{"train":split(a),"development":split(v),"holdout":split(t)},
       "holdout":{"model":score(t,lambda x:decide(root,x)[0][1]),"centroid":score(t,cm),"majority":score(t,lambda _:mu)}}
    limits=[[min(v),max(v)] for v in zip(*(x for _,x,_ in train))]
    return {"schema":"sonarledger.v1","attribution":CREDIT,"dataset_sha256":DATA,"labels":LABELS,"tree":root,"limits":limits},e
def validate(m):
    if m.get("schema")!="sonarledger.v1" or m.get("attribution")!=CREDIT or m.get("dataset_sha256")!=DATA or m.get("labels")!=LABELS:raise ValueError("unknown source or model ABI")
    good=lambda q:type(q) in (int,float) and math.isfinite(q)
    if len(m["limits"])!=N or any(len(v)!=2 or not all(map(good,v)) or v[0]>v[1] for v in m["limits"]):raise ValueError("invalid channel bounds")
    def check(q,d):
        if d>12 or not isinstance(q,list) or len(q)!=4:raise ValueError("invalid tree shape")
        if isinstance(q[2],list):
            if type(q[0]) is not int or not 0<=q[0]<N or not good(q[1]):raise ValueError("invalid split")
            check(q[2],d+1);check(q[3],d+1)
        elif any(type(x) is not int or x<0 for x in q) or not sum(q):raise ValueError("invalid leaf votes")
    check(m["tree"],0);return m
def review(rows,m):
    classes={y:0 for y in LABELS};seen=collections.Counter(x for _,x,_ in rows);rec=[]
    for i,x,y in rows:
        v=decide(m["tree"],x);p=v[0][1];n=sum(k for k,_ in v)
        outside=[k+1 for k,(a,(lo,hi)) in enumerate(zip(x,m["limits"])) if not lo<=a<=hi]
        flags=[]
        if seen[x]>1:flags.append("repeated_vector")
        if outside:flags.append("outside_fit_ranges")
        separation=(v[0][0]-v[1][0])/n
        if separation<.25:flags.append("low_leaf_vote_gap")
        if not flags:classes[p]+=1
        rec.append({"row":i,"pattern":p,"reference":y,"review_reasons":flags,"outside_channels":outside,"vote_gap":round(separation,8)})
    return {"rows":len(rows),"unflagged_pattern_counts":classes,"flagged_rows":len(rows)-sum(classes.values()),"records":rec}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":r=review(parse(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))))
        else:
            w,e=train(load_source(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",e)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
            r=e
        print(j(r),end="");return 0
    except (ValueError,OSError,KeyError,TypeError,OverflowError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
