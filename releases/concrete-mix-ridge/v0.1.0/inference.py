# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Portable standard-library inference and benchmark replay."""
import csv
import hashlib
import itertools
import json
import math
import sys
from pathlib import Path
HEADER = ("cement","slag","fly_ash","water","superplasticizer","coarse_aggregate",
          "fine_aggregate","age_days","strength_mpa")

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SEED = "stackweft-concrete-mix-split-v1"
PARTS = ("train","validation","test")


def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)


def mixtures(path):
    if path.stat().st_size>1024*1024:
        raise ValueError("oversized dataset")
    with path.open(newline="",encoding="utf-8") as f:
        r=csv.reader(f)
        if tuple(next(r,[]))!=HEADER:
            raise ValueError("unexpected observation header")
        raw=[tuple(float(v) for v in row) for row in r]
    for row in raw:
        if (len(row)!=9 or not all(math.isfinite(v) and 0<=v<=5000 for v in row)
                or row[7]<=0):
            raise ValueError("invalid observation")
    return sorted(set(raw)),len(raw)


def split(rows):
    groups=sorted({r[:7] for r in rows},key=lambda r:hashlib.sha256(
        (SEED+encode(r)).encode()).digest())
    cut1=len(groups)*7//10
    cut2=len(groups)*85//100
    tags={r:PARTS[0 if i<cut1 else 1 if i<cut2 else 2] for i,r in enumerate(groups)}
    return {k:[r for r in rows if tags[r[:7]]==k] for k in PARTS}


def split_hash(rows):
    return hashlib.sha256(encode(rows).encode()).hexdigest()


def features(x,mean,scale,degree,log_age):
    if (not isinstance(x,(tuple,list)) or len(x)!=8 or
        any(type(a) not in (int,float) or not (0<=a<=5000) for a in x) or x[7]<=0):
        raise ValueError("expected seven mixture quantities and a positive age")
    v=(*x[:7],math.log1p(x[7]) if log_age else x[7])
    z=[(a-b)/c for a,b,c in zip(v,mean,scale)]
    return [1.0]+[math.prod(z[i] for i in ix) for k in range(1,degree+1)
                  for ix in itertools.combinations_with_replacement(range(8),k)]


def unique(fields):
    out={}
    for k,v in fields:
        if k in out:
            raise ValueError("duplicate model key")
        out[k]=v
    return out


def load(path):
    if path.stat().st_size>65536:
        raise ValueError("oversized model")
    m=json.loads(path.read_bytes(),object_pairs_hook=unique)
    if not isinstance(m,dict):
        raise ValueError("model must be an object")
    degree=m.get("degree") if isinstance(m,dict) else None
    if (m.get("schema")!="stackweft.concrete-mix-ridge.v1" or degree not in (2,3)
            or type(degree) is not int or m.get("log_age") is not True or m.get("attribution")!=ATTR
            or m.get("inputs")!=list(HEADER[:8])):
        raise ValueError("unsupported model")
    for k in ("mean","scale"):
        if not isinstance(m.get(k),list) or len(m[k])!=8 or any(
            type(v) not in (float,int) or not -5000<=v<=5000 for v in m[k]):
            raise ValueError("invalid normalization")
    if any(v<1e-6 for v in m["scale"]):
        raise ValueError("invalid scale")
    q=m.get("coefficients"); step=m.get("step")
    if (not isinstance(q,list) or len(q)!=math.comb(8+degree,degree) or
            any(type(v) is not int or abs(v)>32767 for v in q) or
            type(step) not in (int,float) or not 0<step<=1):
        raise ValueError("invalid quantized coefficients")
    return m


def predict(m,x):
    return math.fsum(a*b for a,b in zip(
        m["coefficients"],features(x,m["mean"],m["scale"],m["degree"],m["log_age"])
    ))*m["step"]


def metrics(rows,fn):
    errors=[abs(r[-1]-fn(r[:8])) for r in rows]
    return {"records":len(rows),"mae_mpa":round(math.fsum(errors)/len(errors),6),
            "rmse_mpa":round(math.sqrt(math.fsum(e*e for e in errors)/len(errors)),6)}


def replay(root):
    rows,_=mixtures(root/"observations.csv")
    m=load(root/"weights.json")
    return {k:metrics(v,lambda x:predict(m,x)) for k,v in split(rows).items()}


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    try:
        if len(sys.argv)!=3:
            raise ValueError("usage: inference.py weights.json example.json")
        m=load(Path(sys.argv[1]))
        example=Path(sys.argv[2])
        if example.stat().st_size>8192:
            raise ValueError("oversized example")
        print(encode({"estimated_mpa":round(predict(m,json.loads(example.read_bytes())),6)}))
    except (ValueError,OSError,TypeError,AttributeError,RecursionError) as exc:
        print("inference:",exc,file=sys.stderr);sys.exit(2)
