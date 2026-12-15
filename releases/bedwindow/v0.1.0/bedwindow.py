"""Audit historical jurisdiction-level aggregate inpatient capacity, offline."""
import argparse
from collections import defaultdict
import csv
from datetime import date,timedelta
from decimal import Decimal,InvalidOperation
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
STEP=timedelta(days=7)
SCHEMA=("state","week_ending","staffed","occupied")
FIT_END=date(2022,12,31)
VALID_END=date(2023,6,30)
SOURCE_SHA="ea4517934dfdb097fd8b5fda563c4e8bc7c18d74e712a34eae9b783c170d062c"
RAW_SHA="cc95017f1a8e43a403a283b5cf3ae0f8f057e7b266bb9184f3c9644beb2429d8"
UPSTREAM=("jurisdiction","week_end_date","avg_inpatient_beds","avg_inpatient_beds_used","num_hospitals_inpatient_beds","num_hospitals_inpatient_beds_used")

def dump(x):return json.dumps(x,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n"

def week(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}",s):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(s)

def count(s):
    if not isinstance(s,str) or not re.fullmatch(r"\d{1,8}(?:\.\d{1,4})?",s):
        raise ValueError("expected nonnegative bounded decimal count")
    return Decimal(s)

def read(path):
    d=defaultdict(dict); blank=0; weekday=None
    if path.stat().st_size>8_000_000:raise ValueError("CSV exceeds 8 MB")
    with path.open(encoding="utf-8-sig",newline="") as f:
        csvr=csv.DictReader(f,strict=True)
        if tuple(csvr.fieldnames or ())!=SCHEMA:raise ValueError("invalid aggregate CSV header")
        for r in csvr:
            if set(r)!=set(SCHEMA) or any(v is None for v in r.values()):raise ValueError("wrong column count")
            s=r["state"]
            if not re.fullmatch("[A-Z]{2}",s):raise ValueError("state must be two uppercase letters")
            w=week(r["week_ending"])
            if weekday is None:weekday=w.weekday()
            if w.weekday()!=weekday:raise ValueError("mixed week-ending weekday")
            if w in d[s]:raise ValueError("duplicate state/week")
            if not r["staffed"] or not r["occupied"]:
                d[s][w]=None;blank+=1;continue
            a,b=count(r["staffed"]),count(r["occupied"])
            if a<=0 or b>a:raise ValueError("occupied exceeds staffed or zero capacity")
            d[s][w]=(a,b)
    if not d:raise ValueError("empty aggregate CSV")
    return dict(d),blank

def project(raw,out):
    if sha256(raw.read_bytes()).hexdigest()!=RAW_SHA:raise ValueError("wrong official CDC source SHA-256")
    with raw.open(encoding="utf-8-sig",newline="") as f:
        r=csv.DictReader(f,strict=True)
        if tuple(r.fieldnames or ())!=UPSTREAM:raise ValueError("unexpected official fields")
        rows=[]
        for v in r:
            state=v["jurisdiction"];end=week(v["week_end_date"].split("T")[0]).isoformat()
            a,b=v["avg_inpatient_beds"],v["avg_inpatient_beds_used"]
            c,d=v["num_hospitals_inpatient_beds"],v["num_hospitals_inpatient_beds_used"]
            if not a or not b or not c or not d or count(c)!=count(d) or count(c)==0 or count(a)==0 or count(b)>count(a):
                a=b=""
            rows.append((state,end,a,b))
    with out.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(SCHEMA);w.writerows(sorted(rows))

def ratio(a,b):return float(b*100/a)

def decsum(rows,i):return sum((p[i] for p in rows),Decimal(0))

def audit(d,start,end,states,line):
    if not states or start>end or (end-start).days%7 or any(not re.fullmatch("[A-Z]{2}",s) for s in states) or len(states)!=len(set(states)):
        raise ValueError("invalid reporting range or required state set")
    if any(w.weekday()!=start.weekday() for obs in d.values() for w in obs):raise ValueError("range must use source week-ending weekday")
    weeks=(end-start).days//7+1
    if weeks>500:raise ValueError("report exceeds 500 weeks")
    out=[]
    for i in range(weeks):
        w=start+i*STEP
        have={s:d.get(s,{}).get(w) for s in states}
        lost=sorted(s for s,v in have.items() if v is None)
        row={"week_ending":w.isoformat(),"missing_or_unusable":lost,"reporting":len(states)-len(lost),"required":len(states)}
        if not lost:
            a,b=decsum(have.values(),0),decsum(have.values(),1)
            q=round(ratio(a,b),8); row.update({"staffed":str(a),"occupied":str(b),"weighted_percent":q,"above_user_threshold":q>=line})
        out.append(row)
    return {"states":sorted(states),"threshold_percent":line,"complete_weeks":sum(not r["missing_or_unusable"] for r in out),"weeks":out}

def xvec(v):
    if not isinstance(v,(list,tuple)) or len(v)!=4 or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<=100 for x in v):
        raise ValueError("provide four finite historical percentage occupancies, newest first")
    last,prev,p2,p3=v
    return [1.0,last-70,last-prev,last-p2,last-p3]

def solve(A,b):
    a=[list(r)+[v] for r,v in zip(A,b)]
    for k in range(len(a)):
        q=max(range(k,len(a)),key=lambda j:abs(a[j][k]))
        a[k],a[q]=a[q],a[k]
        den=a[k][k]
        if abs(den)<1e-12:raise ValueError("singular matrix")
        a[k]=[z/den for z in a[k]]
        for j in range(len(a)):
            if j!=k:
                s=a[j][k];a[j]=[x-s*y for x,y in zip(a[j],a[k])]
    return [round(x[-1],12) for x in a]

def validate(m):
    if not isinstance(m,dict) or m.get("schema")!="stackweft.bedwindow.v1" or m.get("attribution")!=CREDIT:
        raise ValueError("unknown model metadata")
    w=m.get("weights")
    if not isinstance(w,dict) or not w or any(not re.fullmatch("[A-Z]{2}",s) or not isinstance(v,list) or len(v)!=5 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>100 for x in v) for s,v in w.items()):
        raise ValueError("invalid stored coefficients")
    return m

def predict(m,state,v):
    if state not in m["weights"]: raise ValueError("state not trained")
    x=xvec(v)
    y=v[0]+math.fsum(a*b for a,b in zip(m["weights"][state],x))
    return {"historical_model_percent":round(max(0,min(100,y)),8),"previous_week_percent":v[0],"last_four_week_mean_percent":round(math.fsum(v)/4,8)}

def make_examples(d):
    cuts={"fit":[],"validation":[],"test":[]}
    for s,obs in sorted(d.items()):
        for w,b in sorted(obs.items()):
            prior=[obs.get(w-i*STEP) for i in range(1,5)]
            if b is None or any(x is None for x in prior):continue
            cut="fit" if w<=FIT_END else "validation" if w<=VALID_END else "test"
            # No training targets appear on both sides of the cutoff; earlier context is allowed.
            cuts[cut].append((s,w.isoformat(),[round(ratio(*z),8) for z in prior],round(ratio(*b),8)))
    return cuts

def train(d,out):
    cuts=make_examples(d)
    states=sorted(d)
    if any(not a for a in cuts.values()):raise ValueError("missing chronological cut")
    def estimate(alpha):
        coef={}
        for s in states:
            v=[(xvec(x),y-x[0]) for st,day,x,y in cuts["fit"] if st==s]
            if len(v)<20:raise ValueError(f"insufficient fit observations for {s}")
            cols=list(zip(*(x for x,y in v)))
            mat=[[math.fsum(x*y for x,y in zip(a,b))+(alpha if i==j and i>0 else 0) for j,b in enumerate(cols)] for i,a in enumerate(cols)]
            rhs=[math.fsum(a*y for a,(_,y) in zip(c,v)) for c in cols]
            coef[s]=solve(mat,rhs)
        return {"schema":"stackweft.bedwindow.v1","attribution":CREDIT,"weights":coef,"ridge_alpha":alpha}
    def metrics(m,rows):
        errors=defaultdict(list)
        for s,day,x,y in rows:
            for k,p in predict(m,s,x).items():
                errors[k].append(abs(p-y))
        return {k:round(math.fsum(v)/len(v),8) for k,v in sorted(errors.items())}
    candidates=[estimate(alpha) for alpha in (1,10,50,200)]
    m=min(candidates,key=lambda q:(metrics(q,cuts["validation"])["historical_model_percent"],q["ridge_alpha"]))
    e={}
    for k,v in cuts.items():
        e[k]={"count":len(v),"sha256":sha256(dump(v).encode()).hexdigest(),"mae_percentage_points":metrics(m,v),
              "first":min(z[1] for z in v),"last":max(z[1] for z in v)}
    st,w,x,y=cuts["test"][0]; ex={"state":st,"latest_first":x}
    out.mkdir(parents=True,exist_ok=True)
    for k,v in {"weights":m,"evaluation":e,"example":ex,"example-result":predict(m,st,x)}.items():
        (out/(k+".json")).write_text(dump(v),encoding="utf-8")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="command",required=True)
    a=subs.add_parser("audit");a.add_argument("csv",type=Path);a.add_argument("start");a.add_argument("end")
    a.add_argument("--state",action="append",required=True);a.add_argument("--threshold",type=float,required=True)
    t=subs.add_parser("fit");t.add_argument("csv",type=Path);t.add_argument("out",type=Path)
    m=subs.add_parser("score");m.add_argument("weights",type=Path);m.add_argument("example",type=Path)
    q=subs.add_parser("project");q.add_argument("raw",type=Path);q.add_argument("out",type=Path)
    a=p.parse_args()
    try:
        if a.command=="fit":
            if sha256(a.csv.read_bytes()).hexdigest()!=SOURCE_SHA:raise ValueError("input not the pinned official projection")
            train(read(a.csv)[0],a.out)
        elif a.command=="project":project(a.raw,a.out)
        elif a.command=="score":
            w=validate(json.loads(a.weights.read_text(encoding="utf-8")));v=json.loads(a.example.read_text(encoding="utf-8"))
            sys.stdout.write(dump(predict(w,v["state"],v["latest_first"])))
        else:
            if not math.isfinite(a.threshold) or not 0<=a.threshold<=100:raise ValueError("threshold outside 0 to 100 percent")
            d,blank=read(a.csv);r=audit(d,week(a.start),week(a.end),a.state,a.threshold)
            r["source_blank_rows"]=blank;sys.stdout.write(dump(r))
    except (ValueError,KeyError,TypeError,OSError,InvalidOperation,csv.Error) as e:
        print(f"bedwindow: {e}",file=sys.stderr);return 2
    return 0
if __name__=="__main__":raise SystemExit(main())
