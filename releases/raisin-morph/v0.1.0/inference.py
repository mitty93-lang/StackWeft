"""RaisinMorph portable scoring, Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC. MIT."""
import argparse
from collections.abc import Mapping
import json
import math
from pathlib import Path

FIELDS=('Area','MajorAxisLength','MinorAxisLength','Eccentricity','ConvexArea','Extent','Perimeter')
LABELS=('Kecimen','Besni')
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


def validate(x):
    if (not isinstance(x,dict) or x.get("schema")!="stackweft.raisin-logistic.v1"
        or x.get("features")!=list(FIELDS) or x.get("labels")!=list(LABELS) or x.get("attribution")!=ATTR):
        raise ValueError("Invalid model metadata")
    for key in ("mean","scale","coef"):
        y=x.get(key)
        if not isinstance(y,list) or len(y)!=len(FIELDS) or any(type(v) not in (int,float) or not -1e9<=v<=1e9 for v in y):
            raise ValueError("Invalid model parameters")
    if min(x["scale"])<=0 or type(x.get("intercept")) not in (int,float) or not -1e9<=x["intercept"]<=1e9:
        raise ValueError("Invalid intercept or scale")
    return x


def features(x):
    if not isinstance(x,Mapping) or set(x)!=set(FIELDS):
        raise ValueError("Expected exactly the seven named morphology features")
    r=[x[k] for k in FIELDS]
    if any(type(v) not in (int,float) or not 0<=v<=1e9 for v in r) or not 0<=r[3]<=1 or not 0<=r[5]<=1:
        raise ValueError("Features must be finite and nonnegative; Eccentricity and Extent are fractions")
    return r


def probability(x,row):
    d=math.fsum((v-m)/s*c for v,m,s,c in zip(features(row),x["mean"],x["scale"],x["coef"]))+x["intercept"]
    return 1/(1+math.exp(-d)) if d>=0 else math.exp(d)/(1+math.exp(d))


def predict(x,row):
    p=probability(x,row)
    return {"variety":LABELS[int(p>=.5)],"besni_score":round(p,8)}


def read(path):
    with Path(path).open("rb") as f: raw=f.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError("Input exceeds 2 MB")
    def unique(items):
        d={}
        for k,v in items:
            if k in d: raise ValueError("Duplicate JSON key")
            d[k]=v
        return d
    return json.loads(raw,object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("sample",type=Path)
    p.add_argument("--weights",type=Path,default=Path(__file__).parent/"verified-run/weights.json")
    a=p.parse_args()
    try:
        x=validate(read(a.weights));row=read(a.sample)
        if isinstance(row,list):
            if not 1<=len(row)<=10000: raise ValueError("Batch requires 1–10000 observations")
            result=[predict(x,r) for r in row]
        else: result=predict(x,row)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (KeyError,OSError,ValueError,OverflowError,RecursionError) as e:
        p.exit(2,"RaisinMorph: "+str(e)+"\n")


if __name__=="__main__":
    main()
