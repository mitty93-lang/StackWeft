"""Offline audit and historical particulate-measurement gap estimation."""
import argparse,csv,datetime as dt,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
H="No,year,month,day,hour,PM2.5,PM10,SO2,NO2,CO,O3,TEMP,PRES,DEWP,RAIN,wd,WSPM,station".split(",")
I=(6,7,8,9,10,11,12,16)
N=[H[i] for i in I]
SITE="Aotizhongxin"
ZIP_SHA="b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
SOURCE_SHA="a94fbcfc71708b6ffdc033360163d91efb7f675e496f6b5860929aa96b96351b"
DEV="2015-03-01"
TEST="2016-03-01"
def canonical(v):
    if isinstance(v,dict): return {k:canonical(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [canonical(x) for x in v]
    return int(v) if isinstance(v,float) and v.is_integer() else v
def j(v):
    return json.dumps(canonical(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):
    return hashlib.sha256(b).hexdigest()
def parse(t):
    r=csv.reader(io.StringIO(t),strict=True)
    if [k for k in next(r,[]) if k]!=H: raise ValueError("Unexpected PRSA air quality CSV columns")
    seen=set()
    rows=[]
    for row in r:
        if not any(row): continue
        if len(row)!=len(H) or row[-1]!=SITE: raise ValueError(f"Invalid row or station at line {r.line_num}; expected {SITE}")
        stamp=dt.datetime(*(int(v) for v in row[1:5]))
        if stamp.minute or stamp.second or stamp in seen: raise ValueError(f"Off-hour or repeated timestamp at line {r.line_num}")
        seen.add(stamp)
        def val(i):
            q=row[i].strip()
            if q in ("","NA"): return None
            v=float(q)
            if not math.isfinite(v): raise ValueError(f"Invalid value at line {r.line_num}")
            if i in (5,6,7,8,9,10,16) and v<0: raise ValueError(f"Negative concentration or wind at line {r.line_num}")
            return v
        y=val(5)
        if y is not None and y<0: raise ValueError(f"Invalid reference PM2.5 at line {r.line_num}")
        xs=[val(i) for i in I]
        rows.append((stamp.isoformat(),xs,y))
    if not rows: raise ValueError("No measurements")
    return sorted(rows)
def load_archive(path):
    b=Path(path).read_bytes()
    if sha(b)!=ZIP_SHA: raise ValueError("Source ZIP checksum differs from fixed UCI revision")
    with zipfile.ZipFile(io.BytesIO(b)) as z: b=z.read("PRSA2017_Data_20130301-20170228.zip")
    with zipfile.ZipFile(io.BytesIO(b)) as z: b=z.read(f"PRSA_Data_20130301-20170228/PRSA_Data_{SITE}_20130301-20170228.csv")
    if sha(b)!=SOURCE_SHA: raise ValueError("Source CSV checksum differs")
    return b.decode("ascii")
def features(x,form):
    if form=="single": return x[:1]
    if form=="all": return x
    if form=="extended": return x+[v*v for v in x]+[x[0]*x[i] for i in range(1,len(x))]
    raise ValueError("Unknown model form")
def solve(a,b):
    a=[row[:]+[v] for row,v in zip(a,b)]
    for i in range(len(a)):
        k=max(range(i,len(a)),key=lambda k:abs(a[k][i]))
        a[i],a[k]=a[k],a[i]
        q=a[i][i]
        if abs(q)<1e-12: raise ValueError("Degenerate model")
        a[i]=[x/q for x in a[i]]
        for k in range(len(a)):
            if k!=i:
                q=a[k][i]
                a[k]=[x-q*y for x,y in zip(a[k],a[i])]
    return [r[-1] for r in a]
def fit(rows,form,alpha):
    x=[features(r[1],form) for r in rows]; y=[r[2] for r in rows]
    cols=list(zip(*x)); mean=[statistics.mean(c) for c in cols]
    scale=[statistics.pstdev(c) or 1. for c in cols]; offset=statistics.mean(y)
    q=[[(v-m)/s for v,m,s in zip(row,mean,scale)] for row in x]; p=len(cols)
    a=[[math.fsum(row[i]*row[k] for row in q)+(alpha if i==k else 0.) for k in range(p)] for i in range(p)]
    b=[math.fsum(row[i]*(t-offset) for row,t in zip(q,y)) for i in range(p)]
    return dict(form=form,alpha=alpha,mean=mean,scale=scale,offset=offset,coeff=solve(a,b),
                limits=[[min(c),max(c)] for c in zip(*(r[1] for r in rows))])
def prediction(m,x):
    if len(x)!=len(N) or any(v is None or not math.isfinite(v) for v in x): raise ValueError("All eight finite sensor inputs required")
    q=features(x,m["form"]); in_range=all(lo<=v<=hi for v,(lo,hi) in zip(x,m["limits"]))
    return {"estimate_ug_m3":round(max(0,m["offset"]+math.fsum(c*(v-a)/b for c,v,a,b in zip(m["coeff"],q,m["mean"],m["scale"]))),6),
            "within_training_channel_ranges":in_range}
def score(rows,f):
    e=[f(x)-y for _,x,y in rows]
    return dict(count=len(e),mae=round(statistics.mean(abs(v) for v in e),6),rmse=round(math.sqrt(statistics.mean(v*v for v in e)),6))
def train(rows):
    labeled=[r for r in rows if r[2] is not None and None not in r[1]]
    a=[r for r in labeled if r[0]<DEV]; d=[r for r in labeled if DEV<=r[0]<TEST]; t=[r for r in labeled if r[0]>=TEST]
    if not all((a,d,t)): raise ValueError("Empty split")
    dev=[]
    for form in ("single","all","extended"):
        for alpha in (1,20,100):
            m=fit(a,form,alpha)
            dev.append({"form":form,"alpha":alpha,**score(d,lambda x:prediction(m,x)["estimate_ug_m3"])})
    best=min(dev,key=lambda r:r["mae"]); simple=min((r for r in dev if r["form"]=="single"),key=lambda r:r["mae"])
    model=fit(a+d,best["form"],best["alpha"]); baseline=fit(a+d,"single",simple["alpha"])
    med=statistics.median(r[2] for r in a+d)
    weights={"schema":"airgapcal-v1","attribution":CREDIT,"station":SITE,"features":N,"model":model,"single":baseline,"median":med,"dataset_csv_sha256":SOURCE_SHA}
    def split(s):
        return {"rows":len(s),"first":s[0][0],"last":s[-1][0],"dates_sha256":sha(("\n".join(r[0] for r in s)+"\n").encode())}
    metrics={"all_rows":len(rows),"fit_rows":len(a+d),"excluded_missing":len(rows)-len(labeled),"splits":{k:split(s) for k,s in zip(("train","development","holdout"),(a,d,t))},
             "development":dev,"selected":best,"holdout":{"selected":score(t,lambda x:prediction(model,x)["estimate_ug_m3"]),
             "single":score(t,lambda x:prediction(baseline,x)["estimate_ug_m3"]),"median":score(t,lambda x:med),
             "inside_training_ranges":sum(prediction(model,x)["within_training_channel_ranges"] for _,x,_ in t)}}
    return weights,metrics
def audit(rows,w):
    output=[]; previous=None
    for stamp,x,y in rows:
        now=dt.datetime.fromisoformat(stamp)
        missing=[k for k,v in zip(N,x) if v is None]
        gap=0 if previous is None else max(0,int((now-previous).total_seconds()//3600)-1)
        previous=now
        p=prediction(w["model"],x) if not missing and y is None else None
        state="observed" if y is not None else "withheld_missing_input" if missing else "estimate" if p["within_training_channel_ranges"] else "withheld_outside_training_range"
        output.append(dict(timestamp=stamp,missing_sensor_channels=missing,missing_prior_hours=gap,state=state,observed_ug_m3=y,
                           estimated_ug_m3=p["estimate_ug_m3"] if state=="estimate" else None))
    return {"rows":len(rows),"missing_clock_hours":sum(r["missing_prior_hours"] for r in output),
            "counts":{k:sum(r["state"]==k for r in output) for k in ("observed","estimate","withheld_missing_input","withheld_outside_training_range")},
            "records":output}
def validate(w):
    if w.get("schema")!="airgapcal-v1" or w.get("station")!=SITE or w.get("features")!=N or w.get("attribution")!=CREDIT or w.get("dataset_csv_sha256")!=SOURCE_SHA: raise ValueError("Unexpected model metadata")
    for name in ("model","single"):
        m=w[name]; dim=len(features([0.]*len(N),m["form"]))
        if any(len(m[k])!=dim for k in ("mean","scale","coeff")) or len(m["limits"])!=len(N): raise ValueError("Unexpected weight shape")
        def finite(v): return type(v) in (float,int) and math.isfinite(v)
        if not all(finite(q) for k in ("mean","scale","coeff") for q in m[k]) or not finite(m["offset"]) or any(q<=0 for q in m["scale"]): raise ValueError("Invalid model coefficients")
        if any(len(bounds)!=2 or not all(finite(q) for q in bounds) or bounds[0]>bounds[1] for bounds in m["limits"]): raise ValueError("Invalid model ranges")
    return w
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sp=p.add_subparsers(dest="op",required=True)
    for name in ("audit","predict"):
        s=sp.add_parser(name); s.add_argument("input",type=Path); s.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run"/"weights.json")
    s=sp.add_parser("train"); s.add_argument("input",type=Path); s.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.op=="train":
            w,e=train(parse(load_archive(a.input))); a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",e)): (a.out/(n+".json")).write_text(j(v),encoding="utf-8")
            result=e
        else:
            w=validate(json.loads(a.weights.read_text(encoding="utf-8")))
            if a.op=="audit": result=audit(parse(a.input.read_text(encoding="utf-8")),w)
            else:
                obj=json.loads(a.input.read_text(encoding="utf-8"))
                if not isinstance(obj,dict) or set(obj)!=set(N)|{"station"} or obj.get("station")!=SITE: raise ValueError("Input must identify the Aotizhongxin station and exactly the eight named sensor channels")
                if any(type(obj[k]) not in (int,float) for k in N): raise ValueError("Input values must be numeric")
                result=prediction(w["model"],[obj[k] for k in N])
        print(j(result),end="")
        return 0
    except (ValueError,OSError,KeyError,TypeError,csv.Error) as e: p.exit(2,f"error: {e}\n")
if __name__=="__main__": raise SystemExit(main())
