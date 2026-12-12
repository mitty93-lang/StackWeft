# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Estimate day-ahead rentals using the preceding seven observed totals."""
import argparse
import csv
import hashlib
import json
import math
import re
import sys
from datetime import date,timedelta
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
NAMES=("bias","lag1","lag7","mean7","weekend","annual_sin","annual_cos","trend",
       "lag1_x_weekend","lag7_x_weekend","mean7_x_weekend")
ORIGIN=date(2011,1,1)
TRAIN_END=date(2012,4,30)
VALID_END=date(2012,8,31)


def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)


def unique(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def day(s):
    if not isinstance(s,str) or not re.fullmatch("[0-9]{4}-[0-9]{2}-[0-9]{2}",s):
        raise ValueError("date must be YYYY-MM-DD")
    return date.fromisoformat(s)


def count(n):
    if type(n) is not int or not 0<=n<=1_000_000:
        raise ValueError("rental count must be a nonnegative integer not exceeding one million")
    return n


def read(path):
    if path.stat().st_size>256*1024: raise ValueError("dataset exceeds 256 KiB")
    rows=[]
    with path.open(encoding="utf-8",newline="") as f:
        r=csv.reader(f,strict=True)
        if next(r,[])!=["date","rentals"]: raise ValueError("unexpected data header")
        for ds,y in r:
            t=day(ds)
            if rows and t!=rows[-1][0]+timedelta(days=1): raise ValueError("dates must be consecutive")
            if not re.fullmatch("[0-9]{1,7}",y): raise ValueError("invalid observed count")
            rows.append((t,count(int(y))))
    if len(rows)<8: raise ValueError("at least eight daily rows are required")
    return rows


def split(rows):
    d={"train":[],"validation":[],"test":[]}
    for i in range(7,len(rows)):
        t,y=rows[i]
        past=[r[1] for r in rows[i-7:i]]
        d["train" if t<=TRAIN_END else "validation" if t<=VALID_END else "test"].append((t.isoformat(),past,y))
    if not all(d.values()): raise ValueError("empty benchmark partition")
    return d


def fingerprint(rows):
    return hashlib.sha256(encode(rows).encode()).hexdigest()


def features(ds,past,interactions):
    t=day(ds)
    if not isinstance(past,list) or len(past)!=7: raise ValueError("expected seven counts oldest to newest")
    for v in past: count(v)
    elapsed=(t-ORIGIN).days
    angle=2*math.pi*elapsed/365.2425
    wk=int(t.weekday()>=5)
    lag1,lag7,mean=past[-1]/10000,past[0]/10000,math.fsum(past)/70000
    x=(1.0,lag1,lag7,mean,wk,math.sin(angle),math.cos(angle),elapsed/365.2425)
    return x+(lag1*wk,lag7*wk,mean*wk) if interactions else x


def load(path):
    if path.stat().st_size>16384: raise ValueError("oversized model")
    d=json.loads(path.read_bytes(),object_pairs_hook=unique)
    if (not isinstance(d,dict) or d.get("schema")!="stackweft.bikeshare-daily-ridge.v1"
            or d.get("attribution")!=ATTR or type(d.get("interactions")) is not bool
            or d.get("origin")!=ORIGIN.isoformat()): raise ValueError("unsupported model")
    n=11 if d["interactions"] else 8
    q=d.get("coefficients"); step=d.get("coefficient_step")
    if (d.get("features")!=list(NAMES[:n]) or not isinstance(q,list) or len(q)!=n
            or any(type(v) is not int or abs(v)>32767 for v in q)
            or type(step) not in (float,int) or not 0<step<=1):
        raise ValueError("invalid coefficient vector")
    return d


def predict(d,ds,past):
    x=features(ds,past,d["interactions"])
    return max(0.0,10000*d["coefficient_step"]*math.fsum(a*b for a,b in zip(x,d["coefficients"])))


def metrics(rows,fn):
    e=[abs(y-fn(t,p)) for t,p,y in rows]
    return {"records":len(e),"mae":round(math.fsum(e)/len(e),6),
            "rmse":round(math.sqrt(math.fsum(x*x for x in e)/len(e)),6)}


def replay(root):
    d=load(root/"weights.json")
    return {k:metrics(v,lambda t,p:predict(d,t,p)) for k,v in split(read(root/"daily.csv")).items()}


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    try:
        parser=argparse.ArgumentParser(description=__doc__)
        parser.add_argument("weights",type=Path)
        parser.add_argument("input",type=Path)
        parser.add_argument("--persistence",action="store_true",help="use the last observed day (recommended baseline)")
        a=parser.parse_args()
        model=load(a.weights); p=a.input
        if p.stat().st_size>4096: raise ValueError("oversized input")
        x=json.loads(p.read_bytes(),object_pairs_hook=unique)
        if not isinstance(x,dict) or x.keys()!={"date","previous_seven_rentals"}:
            raise ValueError("use date and previous_seven_rentals")
        ds,past=x["date"],x["previous_seven_rentals"]
        if a.persistence:
            features(ds,past,False)
            y=past[-1]
        else:
            y=predict(model,ds,past)
        print(encode({"estimated_rentals":round(y,6)}))
    except (ValueError,OSError,RecursionError) as exc:
        print("inference:",exc,file=sys.stderr);sys.exit(2)
