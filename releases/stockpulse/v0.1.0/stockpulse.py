"""Offline review of anonymous product quantities and one-week forecasts."""
import argparse,csv,collections,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
ARCHIVE="dededa20f199af8f2bb96184bb1696befda902849a700bde283fe763afc90ba9"
CSV="6f939a928c04820bc291a6184f4f1d0be694b8de58d949e808852804f25969c3"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
WARM=12; DEV=33; HOLD=41
def canonical(v):
    if isinstance(v,dict):return {k:canonical(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canonical(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canonical(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(s):
    r=csv.reader(io.StringIO(s),strict=True);h=next(r,[])
    if not h or h[0]!="Product_Code":raise ValueError("expected Product_Code as first CSV column")
    n=0
    while n+1<len(h) and h[n+1]==f"W{n}":n+=1
    if n<4 or len(set(h))!=len(h):raise ValueError("need unique consecutive week columns starting at W0")
    if n+1!=len(h) and (n!=52 or h[n+1:]!=["MIN","MAX"]+[f"Normalized {i}" for i in range(52)]):
        raise ValueError("noncontiguous week columns or unrecognized trailing fields")
    data={}
    for i,row in enumerate(r,2):
        if not any(row):continue
        if len(row)!=len(h):raise ValueError(f"column mismatch on line {i}")
        sku=row[0].strip()
        if not sku or sku in data:raise ValueError(f"missing or duplicate product on line {i}")
        def val(q):
            q=q.strip()
            if not q:return None
            if not q.isascii() or not q.isdecimal() or len(q)>10:raise ValueError(f"expected nonnegative count on line {i}")
            return int(q)
        data[sku]=tuple(val(x) for x in row[1:n+1])
    if not data:raise ValueError("empty product data")
    return data
def load_source(b):
    if sha(b)!=ARCHIVE:raise ValueError("wrong authentic dataset ZIP")
    with zipfile.ZipFile(io.BytesIO(b)) as z:r=z.read("Sales_Transactions_Dataset_Weekly.csv")
    if sha(r)!=CSV:raise ValueError("wrong authentic dataset CSV")
    return parse(r.decode("utf-8-sig"))
def zeros(xs):
    k=0
    for x in reversed(xs):
        if x!=0:break
        k+=1
    return k
def stats(xs):
    n=len(xs);z=zeros(xs);p=[v for v in xs if v>0];k=len(p);s=sum(p)
    tier=min(10,(s//max(k,1)).bit_length())
    band=0 if k*4<=n else 1 if k*4<=3*n else 2
    zclass=min(3,(z+1).bit_length()-1)
    return f"{tier}/{band}/{zclass}",k,s
def examples(data,first,last,n):
    return [(str(sku),i,v[i-n:i],v[i]) for i in range(first,last) for sku,v in sorted(data.items())
            if i<len(v) and v[i] is not None and None not in v[i-n:i]]
def learn(ds,n):
    bins={};fallback=[0,0,0]
    for _,_,x,y in ds:
        k,_,_=stats(x); q=bins.setdefault(k,[0,0,0])
        for row in (q,fallback):
            row[0]+=1;row[1]+=int(y>0);row[2]+=y
    return {"window":n,"bins":bins,"fallback":fallback}
def estimate(m,x,prior):
    n=m["window"]; key,k,total=stats(x)
    if n!=len(x):raise ValueError("forecast window length mismatch")
    parent,yes,vol=m["fallback"]
    b,v,s=m["bins"].get(key,[0,0,0])
    # Smooth sparse buckets toward a pooled occurrence rate and toward a unit-size level.
    base_rate=(v+4*yes/parent)/(b+4)
    pooled_size=s/v if v else (total/k if k else vol/max(yes,1))
    rate=(k+prior*base_rate)/(n+prior)
    size=(total+prior*pooled_size)/(k+prior)
    return rate*size
def croston(xs):
    nz=[(i,v) for i,v in enumerate(xs) if v>0]
    if not nz:return 0.
    alpha=.2
    start,qty=nz[0];period=start+1;last=start
    for i,v in nz[1:]:
        qty=(1-alpha)*qty+alpha*v;period=(1-alpha)*period+alpha*(i-last);last=i
    return .9*qty/max(period,1.)
def score(rows,fn):
    e=[fn(x)-v for _,_,x,v in rows]
    return {"pairs":len(e),"mae":round(statistics.mean(map(abs,e)),8),
            "rmse":round(math.sqrt(statistics.mean(z*z for z in e)),8),"mean_error":round(statistics.mean(e),8)}
def train(data):
    if len(data)!=811 or any(len(x)!=52 for x in data.values()):raise ValueError("unexpected authentic panel size")
    cache={n:examples(data,WARM,52,n) for n in (4,8,12)}
    trials=[]
    for n,v in cache.items():
        a=[q for q in v if q[1]<DEV]; b=[q for q in v if DEV<=q[1]<HOLD]
        model=learn(a,n)
        for prior in (1,4,12,24):
            out=score(b,lambda x:estimate(model,x,prior))
            trials.append({"window":n,"prior":prior,**out})
    best=min(trials,key=lambda p:(p["mae"],p["window"],p["prior"]))
    n=best["window"];pr=best["prior"]
    a=[q for q in cache[n] if q[1]<HOLD]; b=[q for q in cache[n] if q[1]>=HOLD]
    model=learn(a,n); h=[q for q in cache[12] if q[1]>=HOLD]
    # Align comparators to exactly the same full-window eligible targets.
    keys={(sku,i) for sku,i,_,_ in h}
    b=[q for q in b if (q[0],q[1]) in keys]
    assert len(b)==len(h)
    hold={"model":score(b,lambda x:estimate(model,x,pr)),"latest":score(h,lambda x:x[-1]),
          "average4":score(h,lambda x:statistics.mean(x[-4:])),"croston12":score(h,croston)}
    weight={"schema":"stockpulse.v1","attribution":CREDIT,"dataset_sha256":CSV,"model":model,"prior":pr}
    e={"products":len(data),"raw_weeks":52,"fixed_fit_targets":list(range(WARM,DEV)),"development_targets":list(range(DEV,HOLD)),"holdout_targets":list(range(HOLD,52)),
       "final_fit_pairs":len(a),"holdout_pair_sha256":sha(("".join(j([sku,i,y]) for sku,i,_,y in h)).encode()),"validation_candidates":trials,
       "selected":best,"holdout":hold}
    return weight,e
def validate(w):
    if w.get("schema")!="stockpulse.v1" or w.get("dataset_sha256")!=CSV or w.get("attribution")!=CREDIT or w.get("prior") not in (1,4,12,24):raise ValueError("invalid weights schema")
    m=w["model"]
    if m["window"] not in (4,8,12) or not isinstance(m["bins"],dict):raise ValueError("invalid lookup table")
    def counts(v):
        return len(v)==3 and all(type(q) is int and q>=0 for q in v) and v[0]>=v[1] and v[2]>=v[1]
    if not counts(m["fallback"]) or m["fallback"][0]<=0 or any(not counts(v) for v in m["bins"].values()):raise ValueError("invalid count totals")
    return w
def audit(data,w,issue=None):
    n=w["model"]["window"];wmax=len(next(iter(data.values())))-1
    issue=wmax if issue is None else issue
    if issue<3 or issue>wmax:raise ValueError("issue week must be a recorded week with at least W0–W3")
    rows=[]
    for sku,r in sorted(data.items()):
        used=r[:issue+1]; x=used[-n:]
        flags=[]
        if len(x)<n or None in x:flags.append("incomplete_forecast_window")
        if any(q is None for q in used):flags.append("missing_history")
        if zeros(used)>=3:flags.append("three_or_more_observed_zero_weeks")
        pred=None if "incomplete_forecast_window" in flags else round(estimate(w["model"],x,w["prior"]),6)
        rows.append({"product":sku,"issues":flags,"week_observed_as_of":issue,"target_week":issue+1,"modeled_purchased_units":pred,
                     "trailing_observed_zero_weeks":zeros(used),"missing_through_issue":sum(q is None for q in used)})
    return {"products":len(rows),"forecast_rows":sum(r["modeled_purchased_units"] is not None for r in rows),"target_week":issue+1,"rows":rows}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--issue",type=int);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":
            w=validate(json.loads(a.weights.read_text(encoding="utf-8")));r=audit(parse(a.input.read_text(encoding="utf-8-sig")),w,a.issue)
        else:
            w,e=train(load_source(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for k,v in (("weights",w),("evaluation",e)):(a.out/(k+".json")).write_text(j(v),encoding="utf-8")
            r=e
        print(j(r),end="");return 0
    except (ValueError,TypeError,OSError,KeyError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
