"""LessonWeave: local cohort-level curriculum review from formative scores."""
import argparse
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import sys
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
KEYS=("goal_study","goal_repetition","related_study","related_exam")
WORKBOOK="Data_User_Modeling_Dataset_Hamdi Tolga KAHRAMAN.xls"
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}")
MIN_COHORT=8
ACTIONS={"practice_then_check","review_prerequisite","extend_with_feedback","maintain_and_review"}

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def data(p,cap):
    if p.stat().st_size>cap:raise ValueError("file exceeds limit")
    return p.read_bytes()
def parse(b):
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("duplicate JSON object key")
            out[k]=v
        return out
    return json.loads(b,object_pairs_hook=pairs)
def num(v):
    if type(v) not in (int,float) or not 0<=v<=1:raise ValueError("measurements must be numeric values in [0,1]")
    return float(v)
def feature(r):
    if not isinstance(r,dict) or set(r)!=set(KEYS):raise ValueError("a measurement contains only the four published fields")
    return tuple(num(r[k]) for k in KEYS)
def clip(v):return min(1.0,max(0.0,v))

def original(blob):
    import xlrd  # Legacy workbook bridge, needed only for reproducible training.
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        matches=[n for n in z.namelist() if n.split("/")[-1]==WORKBOOK]
        if len(matches)!=1 or z.getinfo(matches[0]).file_size>300000:raise ValueError("unexpected original workbook layout")
        x=xlrd.open_workbook(file_contents=z.read(matches[0]),on_demand=True)
    ds={}
    for sh in x.sheets():
        header=None
        rows=[]
        for i in range(sh.nrows):
            arr=sh.row_values(i)
            hx=tuple(str(a).strip().upper() for a in arr[:6])
            if hx[:5]==("STG","SCG","STR","LPR","PEG"):
                header=i;continue
            if header is not None and len(arr)>=5 and all(type(a) in (int,float) for a in arr[:5]):
                rows.append(tuple(num(a) for a in arr[:5]))
        if rows:
            k="test" if "test" in sh.name.lower() else ("train" if "train" in sh.name.lower() else None)
            if k is None or k in ds:raise ValueError("unrecognized source worksheet")
            ds[k]=rows
    if set(ds)!={"train","test"} or min(map(len,ds.values()))<100:raise ValueError("missing official study partition")
    return ds

def features(v,form):
    a,b,c,d=v
    if form=="related": return [d]
    if form=="linear": return list(v)
    if form=="interactions":return [*v,a*b,c*d,d*d]
    raise ValueError("invalid regression form")

def fit(rows,form,reg):
    x=[[1.0,*features(r[:4],form)] for r in rows]; n=len(x[0]); y=[r[4] for r in rows]
    a=[[math.fsum(v[i]*v[j] for v in x)+(reg if i==j and i else 0) for j in range(n)]
       +[math.fsum(v[i]*target for v,target in zip(x,y))] for i in range(n)]
    for i in range(n):
        j=max(range(i,n),key=lambda k:abs(a[k][i]));a[i],a[j]=a[j],a[i]
        f=a[i][i];a[i]=[v/f for v in a[i]]
        for k in range(n):
            if k!=i:
                f=a[k][i];a[k]=[u-f*v for u,v in zip(a[k],a[i])]
    return {"form":form,"coefficients":[round(r[-1],12) for r in a]}

def validate(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","fitted","base","fit_median"} or w["schema"]!="lessonweave.regression.v1":
        raise ValueError("unsupported model")
    for k in ("fitted","base"):
        m=w[k]
        if not isinstance(m,dict) or set(m)!={"form","coefficients"} or not isinstance(m["coefficients"],list):
            raise ValueError("invalid fitted model")
        if len(m["coefficients"])!=1+len(features((0.0,)*4,m["form"])) or any(type(x) not in (int,float) or not -30<=x<=30 for x in m["coefficients"]):
            raise ValueError("invalid coefficient value or shape")
    num(w["fit_median"])
    return w
def predict(m,v):
    v=features(v,m["form"]);w=m["coefficients"]
    return clip(w[0]+math.fsum(a*b for a,b in zip(w[1:],v)))
def mae(rs,f):
    return round(statistics.fmean(abs(f(r[:4])-r[4]) for r in rs),10)

def batches(ib):
    source=parse(ib)
    if not isinstance(source,list) or not 1<=len(source)<=40:raise ValueError("expected one to 40 anonymous cohorts")
    seen=set();out=[]
    for g in source:
        if not isinstance(g,dict) or set(g)!={"cohort","measurements"} or not isinstance(g["cohort"],str) or not ID.fullmatch(g["cohort"]) or g["cohort"] in seen:
            raise ValueError("each cohort must have a unique non-person identifier")
        r=g["measurements"]
        if not isinstance(r,list) or not MIN_COHORT<=len(r)<=2000:
            raise ValueError("each curriculum cohort needs 8 to 2,000 anonymous measurement rows")
        out.append((g["cohort"],[feature(v) for v in r]));seen.add(g["cohort"])
    return out

def plan(ib,wb):
    w=validate(parse(wb)); groups=[]
    for name,rows in batches(ib):
        s=round(statistics.fmean(predict(w["fitted"],x) for x in rows),5)
        base=round(statistics.fmean(predict(w["base"],x) for x in rows),5)
        rel=round(statistics.fmean(x[3] for x in rows),5)
        # Transparent educational planning rule, not a fitted causal intervention model.
        if rel<0.45: rec="review_prerequisite"
        elif s<0.55: rec="practice_then_check"
        elif s>=0.72: rec="extend_with_feedback"
        else: rec="maintain_and_review"
        groups.append({"cohort":name,"rows":len(rows),"estimated_mean":s,"related_only_mean":base,
                       "observed_related_mean":rel,"fit_median_reference":w["fit_median"],"review_prompt":rec})
    return {"schema":"lessonweave.plan.v1","attribution":OWNER,"input_sha256":sha(ib),"weights_sha256":sha(wb),"cohorts":groups}

def follow(ib,wb,rb,obs,choices):
    exp=plan(ib,wb)
    if parse(rb)!=exp:raise ValueError("plan receipt does not match exact original input and weights")
    known={x["cohort"]:x for x in exp["cohorts"]};a=parse(choices);b=parse(obs)
    if not isinstance(a,dict) or set(a)!={"plan_sha256","accepted_paths"} or a["plan_sha256"]!=sha(rb) or not isinstance(a["accepted_paths"],dict) or set(a["accepted_paths"])!=set(known):
        raise ValueError("explicit educator choice is required for every cohort and exact plan receipt")
    if not isinstance(b,dict) or set(b)!=set(known):
        raise ValueError("outcomes must identify exactly the reviewed cohorts")
    out=[]
    for g,p in sorted(known.items()):
        action=a["accepted_paths"][g]; outcomes=b[g]
        if not isinstance(action,str) or action not in ACTIONS:raise ValueError("unrecognized lesson path")
        if not isinstance(outcomes,list) or len(outcomes)!=p["rows"]:raise ValueError("outcome count differs from the declared cohort")
        y=round(statistics.fmean(num(v) for v in outcomes),5)
        out.append({**p,"educator_path":action,"observed_goal_mean":y,"estimated_minus_observed":round(p["estimated_mean"]-y,5)})
    return {"schema":"lessonweave.observation-review.v1","attribution":OWNER,
            "plan_sha256":sha(rb),"outcomes_sha256":sha(obs),"decisions_sha256":sha(choices),"cohorts":out}

def train(blob,out):
    d=original(blob);hashkey=lambda r:sha(dump(r[:4]).encode())
    fit_rows=[];dev=[]
    for row in d["train"]:
        (dev if int(hashkey(row)[:8],16)%5==0 else fit_rows).append(row)
    train_match={hashkey(r) for r in d["train"]}
    holdout=[r for r in d["test"] if hashkey(r) not in train_match]
    if min(len(fit_rows),len(dev),len(holdout))<35:raise ValueError("independent source split too small")
    bas=fit(fit_rows,"related",.01)
    candidates={(form,a):fit(fit_rows,form,a) for form in ("linear","interactions") for a in (.01,.10,1.,5.)}
    best=min(candidates,key=lambda c:(mae(dev,lambda x:predict(candidates[c],x)),c))
    m=candidates[best];med=statistics.median(r[4] for r in fit_rows)
    w=validate({"schema":"lessonweave.regression.v1","attribution":OWNER,"base":bas,"fitted":m,"fit_median":med})
    wb=dump(w).encode()
    e={"source_sha256":sha(blob),"attribution":OWNER,"holdout_sha256":sha(dump(holdout).encode()),
       "train_rows":len(fit_rows),"development_rows":len(dev),"test_rows":len(holdout),
       "upstream_train_rows":len(d["train"]),"upstream_test_rows":len(d["test"]),
       "heldout_overlap_removed":len(d["test"])-len(holdout),"selected_form":best[0],"selected_penalty":best[1],
       "heldout_mae":mae(holdout,lambda x:predict(m,x)),"heldout_related_only_mae":mae(holdout,lambda x:predict(bas,x)),
       "heldout_median_mae":mae(holdout,lambda x:med),
       "development_fitted_mae":mae(dev,lambda x:predict(m,x)),"development_related_only_mae":mae(dev,lambda x:predict(bas,x))}
    # Reformat actual published anonymous measurements. Example grouping itself is demonstrative, not a reported class.
    ga=[{"cohort":"archive-example-1","measurements":[dict(zip(KEYS,row[:4])) for row in holdout[:10]]},
        {"cohort":"archive-example-2","measurements":[dict(zip(KEYS,row[:4])) for row in holdout[10:20]]}]
    ib=dump(ga).encode();rb=dump(plan(ib,wb)).encode()
    ob=dump({g["cohort"]:[r[4] for r in holdout[i*10:(i+1)*10]] for i,g in enumerate(ga)}).encode()
    cb=dump({"plan_sha256":sha(rb),"accepted_paths":{r["cohort"]:r["review_prompt"] for r in parse(rb)["cohorts"]}}).encode()
    receipt=dump(follow(ib,wb,rb,ob,cb)).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,c in (("weights.json",wb),("evaluation.json",dump(e).encode()),("example.json",ib),("example-plan.json",rb),
                 ("example-outcomes.json",ob),("example-choices.json",cb),("example-review.json",receipt)):
        (out/f).write_bytes(c)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("plan","review"):
        q=s.add_parser(k);q.add_argument("input",type=Path)
        q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="review":q.add_argument("plan",type=Path);q.add_argument("outcomes",type=Path);q.add_argument("choices",type=Path)
    q=s.add_parser("train");q.add_argument("archive",type=Path);q.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(data(a.archive,800000),a.output);return 0
        b=data(a.input,6_000_000);w=data(a.weights,250000)
        r=plan(b,w) if a.cmd=="plan" else follow(b,w,data(a.plan,500000),data(a.outcomes,3_000_000),data(a.choices,75000))
        print(dump(r),end="");return 0
    except (TypeError,ValueError,KeyError,OSError,ImportError,zipfile.BadZipFile) as e:
        print(f"lessonweave: {e}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
