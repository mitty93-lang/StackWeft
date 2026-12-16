"""Offline historical univariate forecast and classroom exercise."""
import argparse,csv,hashlib,io,json,math,re,statistics,sys
from collections import defaultdict
from datetime import date,timedelta
from pathlib import Path

NAME="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SITE="01646500"
STEP=timedelta(days=1)
WIDTH=14
LEAD=3
TRAIN_END=date(2010,12,31)
VALID_END=date(2016,12,31)
LAST=date(2022,12,31)
SCHEMA="stackweft.flowlesson.model.v1"
MAX=10*1024*1024
PIN=re.compile("[a-f0-9]{64}")

def sha(b):return hashlib.sha256(b).hexdigest()
def json_bytes(obj):return (json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def read(p,expected=None):
    if p.is_symlink() or not p.is_file():raise ValueError("requires regular local file")
    with p.open("rb") as f:raw=f.read(MAX+1)
    if len(raw)>MAX or (expected is not None and (not PIN.fullmatch(expected) or sha(raw)!=expected)):
        raise ValueError("input digest mismatch or size exceeds limit")
    return raw
def parse_json(raw):
    def no_repeats(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError("duplicate key")
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=no_repeats)
def source(raw):
    data=raw.decode("utf-8").splitlines()
    rows=[i for i in data if i and not i.startswith("#")]
    d=csv.DictReader([rows[0]]+rows[2:],delimiter="\t")
    keys=[k for k in d.fieldnames if k.endswith("_00060_00003")]
    if len(keys)!=1 or keys[0]+"_cd" not in d.fieldnames:
        raise ValueError("expected a single daily mean discharge series")
    value=keys[0]
    output={}
    for r in d:
        day=date.fromisoformat(r["datetime"]); q=r[value+"_cd"].split(":")
        if day in output or r["agency_cd"]!="USGS" or r["site_no"]!=SITE: raise ValueError("duplicate day or invalid site")
        if q!=["A"] or not r[value]:continue
        x=float(r[value])
        if not 0<x<=2e6:raise ValueError("discharge outside supported cfs range")
        output[day]=x
    if len(output)<7000:raise ValueError("historical source lacks useful coverage")
    return output
def window_digest(rows):
    return sha("".join(f"{t.isoformat()},{y:.5f}\n" for t,_,y in rows).encode())
def examples(obs):
    groups=[[],[],[]]
    for target in sorted(obs):
        hist=[obs.get(target-(j+LEAD)*STEP) for j in range(WIDTH-1,-1,-1)]
        if None in hist or target>LAST:continue
        i=0 if target<=TRAIN_END else 1 if target<=VALID_END else 2
        groups[i].append((target,hist,obs[target]))
    if min(map(len,groups))<500:raise ValueError("chronological splits incomplete")
    return groups
def features(target,h,family):
    logs=[math.log1p(x) for x in h]
    z=logs[-1]
    trig=target.timetuple().tm_yday*math.tau/365.25
    x=[1.0,z,z-logs[-2],z-logs[-3],z-logs[-7],z-statistics.mean(logs),math.sin(trig),math.cos(trig)]
    if family=="hinges":
        x.extend([max(0.0,z-t) for t in (7.5,8.5,9.5,10.5)])
        x.extend([max(0.0,z-logs[-2]),max(0.0,logs[-2]-z),logs[-2]-logs[-3],statistics.pstdev(logs)])
    return x
def solve(matrix, b):
    n=len(b); w=[list(y)+[z] for y,z in zip(matrix,b)]
    for k in range(n):
        p=max(range(k,n),key=lambda i:abs(w[i][k]))
        w[k],w[p]=w[p],w[k]; scale=w[k][k]
        if abs(scale)<1e-12: raise ValueError("singular model")
        w[k]=[v/scale for v in w[k]]
        for i in range(n):
            if i!=k:
                s=w[i][k]
                w[i]=[a-s*x for a,x in zip(w[i],w[k])]
    return [round(r[-1],12) for r in w]
def fit(rows,family,reg):
    n=len(features(rows[0][0],rows[0][1],family))
    gram=[[0.0]*n for _ in range(n)];b=[0.0]*n
    for target,h,y in rows:
        x=features(target,h,family); log=math.log1p(y)
        for i,u in enumerate(x):
            b[i]+=u*log
            for j,v in enumerate(x):
                gram[i][j]+=u*v
    for i in range(1,n):gram[i][i]+=reg
    return solve(gram,b)
def numeric(x,low,high):
    return type(x) in (int,float) and math.isfinite(x) and low<=x<=high
def validate(w):
    if set(w)!={"schema","site","lead_days","history_days","family","regularization","beta","credit","source_sha256","expected_site_only"} or w["schema"]!=SCHEMA or w["credit"]!=NAME or w["site"]!=SITE or w["lead_days"]!=LEAD or w["history_days"]!=WIDTH or w["expected_site_only"] is not True:
        raise ValueError("unsupported model identity")
    if w["family"] not in ("linear","hinges") or not isinstance(w["beta"],list) or len(w["beta"])!=(16 if w["family"]=="hinges" else 8) or not all(numeric(x,-100,100) for x in w["beta"]) or not numeric(w["regularization"],0,2000) or not PIN.fullmatch(w["source_sha256"]):
        raise ValueError("invalid model")
    return w
def forecast(w,target,h):
    return round(max(0.0,math.expm1(min(math.log1p(2e6), max(0.0,math.fsum(x*b for x,b in zip(features(target,h,w["family"]),w["beta"])))))),6)
def named_model(family,reg,beta,digest):
    return validate(dict(schema=SCHEMA,site=SITE,lead_days=LEAD,history_days=WIDTH,family=family,regularization=reg,beta=beta,
                         credit=NAME,source_sha256=digest,expected_site_only=True))
def metrics(rows,pred):
    y=[abs(pred(day,h)-v) for day,h,v in rows]
    return {"rows":len(rows),"mae_cfs":round(statistics.mean(y),6),"rmse_cfs":round(math.sqrt(statistics.mean(z*z for z in y)),6)}
def evaluate(rows,w,months):
    return {"fit":metrics(rows,lambda t,h:forecast(w,t,h)),
            "persistence":metrics(rows,lambda t,h:h[-1]),"seasonal_median":metrics(rows,lambda t,h:months[str(t.month)])}
def fit_all(src,digest):
    train,valid,test=examples(source(src))
    months={str(m):statistics.median(y for t,_,y in train if t.month==m) for m in range(1,13)}
    metrics_by_candidate=[]
    for family in ("linear","hinges"):
        for reg in (0.2,2.0,20.0,200.0):
            w=named_model(family,reg,fit(train,family,reg),digest)
            m=evaluate(valid,w,months)["fit"]
            metrics_by_candidate.append((m["mae_cfs"],family,reg,w))
    best=sorted(metrics_by_candidate,key=lambda x:x[:3])[0]
    w=best[-1]
    outcome=evaluate(test,w,months)
    cut=statistics.quantiles([y for _,_,y in train],n=10,method="inclusive")[-1]
    slices={k:evaluate(rows,w,months) for k,rows in
       (("lower_observed_flow",[r for r in test if r[-1]<cut]),("upper_training_decile",[r for r in test if r[-1]>=cut]))}
    result={"schema":"stackweft.flowlesson.evaluation.v1","credit":NAME,"training_input_sha256":digest,
            "splits":{k:dict(rows=len(v),start=v[0][0].isoformat(),end=v[-1][0].isoformat(),digest=window_digest(v))
            for k,v in zip(("train","validation","test"),(train,valid,test))},
            "validation_selection":[dict(mae_cfs=i,family=f,regularization=r) for i,f,r,_ in sorted(metrics_by_candidate,key=lambda x:x[:3])],
            "test":outcome,"slices":slices,"training_high_decile_cfs":cut,
            "qualified":outcome["fit"]["mae_cfs"]<min(outcome[k]["mae_cfs"] for k in ("persistence","seasonal_median"))}
    sample=test[343]
    exercise=exercise_input(sample[0],sample[1])
    return w,result,exercise,{"target_date":exercise["target_date"],"observed_cfs":sample[2]}

def exercise_input(target,h):
    return {"site":SITE,"target_date":target.isoformat(),"history":[{"date":(target-(j+LEAD)*STEP).isoformat(),"cfs":x}
            for j,x in zip(range(WIDTH-1,-1,-1),h)]}
def run_exercise(w, ex):
    if set(ex)!={"site","target_date","history"} or ex["site"]!=SITE:raise ValueError("invalid exercise site or fields")
    t=date.fromisoformat(ex["target_date"])
    if not date(2017,1,1)<=t<=LAST or t.isoformat()!=ex["target_date"]:
        raise ValueError("exercise date outside qualified historical period")
    points=ex["history"]
    if not isinstance(points,list) or len(points)!=WIDTH:raise ValueError("14 prior days are required")
    h=[]
    for j,o in zip(range(WIDTH-1,-1,-1),points):
        if set(o)!={"date","cfs"} or o["date"]!=(t-(j+LEAD)*STEP).isoformat() or not numeric(o["cfs"],0.001,2e6):
            raise ValueError("invalid, missing, overlapping or non-consecutive history")
        h.append(o["cfs"])
    return {"site":SITE,"target_date":t.isoformat(),"lead_days":LEAD,
            "forecast_cfs":forecast(w,t,h),"persistence_cfs":h[-1]}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    a=p.add_subparsers(dest="mode",required=True)
    f=a.add_parser("fit");f.add_argument("rdb",type=Path);f.add_argument("--source-sha256",required=True);f.add_argument("out",type=Path)
    e=a.add_parser("lesson",help="emit one blind held-out exercise from pinned historical observations")
    e.add_argument("rdb",type=Path);e.add_argument("--source-sha256",required=True);e.add_argument("target")
    e.add_argument("--instructor-answer",action="store_true")
    y=a.add_parser("forecast");y.add_argument("weights",type=Path);y.add_argument("--weights-sha256",required=True);y.add_argument("exercise",type=Path)
    z=a.add_parser("score");z.add_argument("weights",type=Path);z.add_argument("--weights-sha256",required=True);z.add_argument("exercise",type=Path)
    z.add_argument("answer",type=Path);z.add_argument("--answer-sha256",required=True);z.add_argument("--estimate-cfs",required=True,type=float)
    ns=p.parse_args()
    try:
        if ns.mode=="fit":
            data=read(ns.rdb,ns.source_sha256)
            out=fit_all(data,ns.source_sha256)
            ns.out.mkdir(mode=0o755)
            for name,obj in zip(("weights","evaluation","exercise","answer"),out):
                (ns.out/(name+".json")).write_bytes(json_bytes(obj))
            return 0 if out[1]["qualified"] else 3
        if ns.mode=="lesson":
            obs=source(read(ns.rdb,ns.source_sha256))
            target=date.fromisoformat(ns.target)
            if target.isoformat()!=ns.target or target<=VALID_END or target>LAST:
                raise ValueError("lesson must be a held-out study date")
            rows=examples(obs)[2]
            matching=next(((t,h,y) for t,h,y in rows if t==target),None)
            if matching is None:raise ValueError("date lacks approved consecutive history or target observation")
            t,h,y=matching
            answer={"target_date":ns.target,"observed_cfs":y}
            sys.stdout.buffer.write(json_bytes(answer if ns.instructor_answer else exercise_input(t,h)))
            return 0
        w=validate(parse_json(read(ns.weights,ns.weights_sha256)))
        ex=parse_json(read(ns.exercise));out=run_exercise(w,ex)
        if ns.mode=="score":
            ans=parse_json(read(ns.answer,ns.answer_sha256))
            if set(ans)!={"target_date","observed_cfs"} or ans["target_date"]!=out["target_date"] or not numeric(ans["observed_cfs"],0,2e6) or not numeric(ns.estimate_cfs,0,2e6):
                raise ValueError("invalid answer date/value or learner estimate")
            y=ans["observed_cfs"]
            out.update(observed_cfs=y,learner_estimate_cfs=ns.estimate_cfs,absolute_error_cfs={
              "learner":round(abs(ns.estimate_cfs-y),6),"forecast":round(abs(out["forecast_cfs"]-y),6),
              "persistence":round(abs(out["persistence_cfs"]-y),6)})
        sys.stdout.buffer.write(json_bytes(out));return 0
    except (OSError,KeyError,TypeError,ValueError,AttributeError) as e:
        print("Input rejected:",e,file=sys.stderr);return 2
if __name__=="__main__":
    sys.exit(main())
