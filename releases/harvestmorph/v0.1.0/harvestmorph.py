"""Offline rice-grain morphology records and declared sample-batch review."""
import argparse,collections,csv,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
ZIP="fe94e42046b829de21b92b0ffb6a22774fde021328cae799faa802a14e8dbed9"
DATA="1af97883100c89de2ea2972f7a28d428f4f1c14711a61defc0b0569e9eb65665"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES="Area Perimeter Major_Axis_Length Minor_Axis_Length Eccentricity Convex_Area Extent".split()
LABELS=["Cammeo","Osmancik"]
def canon(v):
    if isinstance(v,dict):return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def row_values(row):
    v=tuple(float(x) for x in row)
    if len(v)!=7 or any(not math.isfinite(q) for q in v):raise ValueError("expected seven finite measurements")
    return v
def phys(x):
    reasons=[]
    if any(x[i]<=0 for i in (0,1,2,3,5)): reasons.append("nonpositive_size")
    if x[3]>x[2]:reasons.append("minor_axis_exceeds_major")
    if x[0]>x[5]:reasons.append("grain_area_exceeds_convex_area")
    if any(not 0<=x[i]<=1 for i in (4,6)):reasons.append("ratio_outside_0_to_1")
    return reasons
def arff(b):
    if sha(b)!=ZIP:raise ValueError("wrong pinned source ZIP")
    with zipfile.ZipFile(io.BytesIO(b)) as z:v=z.read("Rice_Cammeo_Osmancik.arff")
    if sha(v)!=DATA:raise ValueError("wrong pinned ARFF member")
    x=[];data=False
    for l in v.decode("ascii").splitlines():
        a=l.strip()
        if a.lower()=="@data":data=True;continue
        if not data or not a or a.startswith("%"):continue
        p=a.split(",");f=row_values(p[:-1]);y=p[-1]
        if y not in LABELS:raise ValueError("unrecognized official class")
        x.append((f,y))
    if len(x)!=3810:raise ValueError("unexpected authentic source record count")
    return x
def parse(t):
    r=csv.reader(io.StringIO(t),strict=True);h=next(r,[])
    if h not in (["Batch","Grain"]+FEATURES,["Batch","Grain"]+FEATURES+["Class"]):raise ValueError("unrecognized batch CSV header")
    data=[];seen=set()
    for n,p in enumerate(r,2):
        if not any(p):continue
        if len(p)!=len(h):raise ValueError(f"wrong number of fields on line {n}")
        a,b=p[:2];key=(a,b)
        if not a.strip() or not b.strip() or key in seen:raise ValueError(f"missing or repeated batch/grain identity on line {n}")
        seen.add(key); y=p[-1] if len(h)==10 else None
        if y is not None and y not in LABELS:raise ValueError(f"unrecognized reference label on line {n}")
        data.append((a,b,row_values(p[2:9]),y))
    if not data:raise ValueError("no measurement records")
    return data
def cholesky(a):
    n=len(a);L=[[0.]*n for _ in a]
    for i in range(n):
        for k in range(i+1):
            q=a[i][k]-math.fsum(L[i][j]*L[k][j] for j in range(k))
            L[i][k]=math.sqrt(q) if i==k else q/L[k][k]
    return L
def fit(data,alpha,indices=None):
    if indices is None:indices=list(range(7))
    n=len(indices)
    proj=lambda x:[x[i] for i in indices]
    col=list(zip(*(proj(x) for x,_ in data)));avg=[statistics.mean(v) for v in col];scale=[statistics.pstdev(v) or 1. for v in col]
    def norm(xs):return [(q-a)/s for q,a,s in zip(proj(xs),avg,scale)]
    cls={}
    for y in LABELS:
        x=[norm(x) for x,k in data if k==y]
        c=[statistics.mean(v) for v in zip(*x)];n1=len(x)-1
        if n1<1:raise ValueError("not enough examples in class")
        mat=[[math.fsum((r[i]-c[i])*(r[k]-c[k]) for r in x)/n1 for k in range(n)] for i in range(n)]
        reg=[[(1-alpha)*mat[i][k]+(alpha+.0001 if i==k else 0.) for k in range(n)] for i in range(n)]
        l=cholesky(reg)
        cls[y]={"center":c,"lower":l,"logdet":2*math.fsum(math.log(l[i][i]) for i in range(n))}
    return {"indices":indices,"center":avg,"scale":scale,"class":cls,"alpha":alpha}
def distances(m,row):
    x=[(row[i]-a)/s for i,a,s in zip(m["indices"],m["center"],m["scale"])]
    def calc(q):
        y=[];l=q["lower"]
        for i,(v,c) in enumerate(zip(x,q["center"])): y.append((v-c-math.fsum(l[i][j]*a for j,a in enumerate(y)))/l[i][i])
        return math.fsum(a*a for a in y)+q["logdet"]
    return sorted((calc(q),y) for y,q in m["class"].items())
def score(data,p):
    mat={y:{k:0 for k in LABELS} for y in LABELS}
    for x,y in data:mat[y][p(x)]+=1
    correct=sum(mat[y][y] for y in LABELS)
    ba=statistics.mean(mat[y][y]/sum(mat[y].values()) for y in LABELS)
    return {"rows":len(data),"correct":correct,"balanced_accuracy":round(ba,8),"confusion":mat}
def train(rows):
    by=collections.defaultdict(set);bad=0
    for x,y in rows:
        if phys(x):bad+=1
        else:by[x].add(y)
    conflicts=sum(len(v)>1 for v in by.values())
    clean=[(x,next(iter(y))) for x,y in by.items() if len(y)==1]
    a=[];v=[];t=[]
    def key(x):return sha(("HarvestMorph.split:"+j(x)).encode())
    for y in LABELS:
        d=sorted((r for r in clean if r[1]==y),key=lambda r:key(r[0]));n=len(d);u=n*3//5;k=n*4//5
        a+=d[:u];v+=d[u:k];t+=d[k:]
    trials=[]
    for alpha in (.01,.1,.3,.6,1.):
        m=fit(a,alpha);q=score(v,lambda x:distances(m,x)[0][1]);trials.append({"alpha":alpha,"balanced_accuracy":q["balanced_accuracy"],"correct":q["correct"]})
    best=max(trials,key=lambda q:(q["balanced_accuracy"],q["correct"],q["alpha"]))
    m=fit(a+v,best["alpha"]);simple=fit(a+v,1.);one=fit(a+v,1.,[2])
    metrics={"raw_rows":len(rows),"physically_invalid_excluded":bad,"inconsistent_label_feature_groups":conflicts,"qualified_unique_vectors":len(clean),
             "split":{"before_selection":len(a),"development":len(v),"refit":len(a+v),"holdout":len(t),"holdout_sha256":sha(("".join(j([x,y]) for x,y in t)).encode())},
             "development_candidates":trials,"selected":best,"test":{"model":score(t,lambda x:distances(m,x)[0][1]),
             "centroid":score(t,lambda x:distances(simple,x)[0][1]),"major_axis_only":score(t,lambda x:distances(one,x)[0][1])}}
    limits=[[min(q),max(q)] for q in zip(*(x for x,_ in a+v))]
    return {"schema":"harvestmorph.1","attribution":CREDIT,"data_sha256":DATA,"labels":LABELS,"features":FEATURES,"model":m,"axis_baseline":one,"limits":limits},metrics
def validate(w):
    ok=lambda x:type(x) in (int,float) and math.isfinite(x)
    if w.get("schema")!="harvestmorph.1" or w.get("attribution")!=CREDIT or w.get("data_sha256")!=DATA or w.get("labels")!=LABELS or w.get("features")!=FEATURES:raise ValueError("invalid model contract")
    if len(w["limits"])!=7 or any(len(x)!=2 or not all(map(ok,x)) or x[0]>x[1] for x in w["limits"]):raise ValueError("invalid fitted ranges")
    for name,indices in (("model",list(range(7))),("axis_baseline",[2])):
        m=w[name]; n=len(indices)
        if m["indices"]!=indices or set(m["class"])!=set(LABELS) or len(m["center"])!=n or len(m["scale"])!=n or not all(map(ok,m["center"]+m["scale"])) or any(v<=0 for v in m["scale"]):raise ValueError("invalid fitting dimensions")
        for q in m["class"].values():
            if len(q["center"])!=n or len(q["lower"])!=n or not all(map(ok,q["center"])) or not ok(q["logdet"]):raise ValueError("invalid learned class")
            for i,v in enumerate(q["lower"]):
                if len(v)!=n or not all(map(ok,v)) or v[i]<=0:raise ValueError("invalid lower-triangular matrix")
    return w
def audit(data,w,method="regularized"):
    model=w[{"regularized":"model","major-axis":"axis_baseline"}[method]]
    by={};rec=[]
    identical=collections.Counter((a,x) for a,_,x,_ in data)
    for lot,grain,x,y in data:
        flags=phys(x); z=[k for k,q,(a,b) in zip(FEATURES,x,w["limits"]) if not a<=q<=b]
        p=None;gap=None
        if not flags:
            d=distances(model,x); p=d[0][1];gap=round(d[1][0]-d[0][0],7)
            if gap<.8:flags.append("small_model_score_gap")
        if z:flags.append("outside_fitted_measurement_range")
        if identical[lot,x]>1:flags.append("repeated_measurement_vector")
        b=by.setdefault(lot,{"rows":0,"review_rows":0,"unflagged_counts":{q:0 for q in LABELS},"major_axes":[]})
        b["rows"]+=1
        if flags:b["review_rows"]+=1
        else:b["unflagged_counts"][p]+=1;b["major_axes"].append(x[2])
        rec.append({"batch":lot,"grain":grain,"suggestion":p,"reference":y,"score_gap":gap,"out_of_range":z,"review_reasons":flags})
    for b in by.values():
        c=b.pop("major_axes");b["unflagged_major_axis_median"]=round(statistics.median(c),7) if c else None
        n=sum(b["unflagged_counts"].values())
        b["unflagged_share"]={k:round(v/n,7) for k,v in b["unflagged_counts"].items()} if n else None
    return {"method":method,"grain_rows":len(data),"batches":by,"records":rec}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--method",choices=("regularized","major-axis"),default="regularized");q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":r=audit(parse(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))),a.method)
        else:
            w,r=train(arff(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError,OverflowError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
