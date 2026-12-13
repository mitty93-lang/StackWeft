"""Portable prediction for historical relative CPU performance."""
import argparse
import json
import math
from pathlib import Path
import sys

KEYS=("MYCT","MMIN","MMAX","CACH","CHMIN","CHMAX")

def finite(v):
    return type(v) in (float,int) and math.isfinite(v)

def validate(w):
    if w.get("schema")!="stackweft.cyclemark.logridge.v1" or w.get("features")!=list(KEYS):
        raise ValueError("unexpected weights schema or feature order")
    for name in ("means","scales","coefficients"):
        if not isinstance(w.get(name),list) or len(w[name])!=len(KEYS) or not all(finite(v) for v in w[name]):
            raise ValueError(f"invalid {name}")
    if min(w["scales"])<=0 or not finite(w.get("intercept")):
        raise ValueError("invalid scales or intercept")
    bounds=w.get("training_bounds")
    if not isinstance(bounds,list) or len(bounds)!=len(KEYS):
        raise ValueError("missing training bounds")
    if any(not isinstance(pair,list) or len(pair)!=2 or not all(finite(y) for y in pair)
           or pair[0]<0 or pair[1]<pair[0] for pair in bounds):
        raise ValueError("invalid training bounds")
    return w

def predict(w, values):
    if not isinstance(values,dict) or set(values)!=set(KEYS):
        raise ValueError("input must contain exactly the six hardware descriptors")
    x=[values[f] for f in KEYS]
    if not all(finite(v) and 0<=v<=1_000_000_000 for v in x) or x[0]==0 or x[1]>x[2] or x[4]>x[5]:
        raise ValueError("invalid descriptors or min/max order")
    terms=[c*(math.log1p(v)-m)/s for c,v,m,s in zip(w["coefficients"],x,w["means"],w["scales"])]
    score=math.fsum([w["intercept"],*terms])
    if not -30<=score<=30:
        raise ValueError("prediction lies outside the supported numerical range")
    return {"estimated_prp":round(max(0,math.expm1(score)),9),
            "outside_training_range":[k for k,v,(lo,hi) in zip(KEYS,x,w["training_bounds"]) if not lo<=v<=hi]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    a=p.parse_args()
    try:
        w=validate(json.loads(a.weights.read_text()))
        print(json.dumps(predict(w,json.loads(a.input.read_text())),sort_keys=True))
    except (TypeError,ValueError,KeyError,AttributeError,OSError) as e:
        print("cyclemark: "+str(e),file=sys.stderr);return 2
    return 0

if __name__=="__main__": sys.exit(main())
