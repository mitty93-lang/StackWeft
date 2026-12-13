"""Estimate historic wind-tunnel sound pressure from five measured inputs. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import itertools
import json
import math
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES=["frequency_hz","angle_deg","chord_m","free_stream_mps","displacement_m"]
SCHEMA="stackweft.airfoil-regression.v1"


def spec(degree):
    return [p for k in range(1,degree+1) for p in itertools.combinations_with_replacement(range(5),k)]


def numeric(a,n):
    if not isinstance(a,list) or len(a)!=n or any(type(x) not in (int,float) or not -1e7<=x<=1e7 for x in a):
        raise ValueError("expected bounded finite numeric input")
    return a


def transform(row):
    f,a,c,v,d=numeric(row,5)
    if min(f,c,v,d)<=0 or a<0:raise ValueError("input outside feature domain")
    return [math.log(f),a,math.log(c),math.log(v),math.log(d)]


def validate(m):
    if (not isinstance(m,dict) or m.keys()!={"schema","attribution","features","degree","mean","scale","weights","bias"}
            or (m["schema"],m["attribution"],m["features"])!=(SCHEMA,CREDIT,FEATURES)
            or type(m["degree"]) is not int or not 1<=m["degree"]<=4):
        raise ValueError("invalid model metadata")
    numeric(m["weights"],len(spec(m["degree"])))
    numeric(m["mean"],5);numeric([m["bias"]],1)
    if min(numeric(m["scale"],5))<=1e-9:raise ValueError("invalid feature scale")
    return m


def infer(m,row):
    x=[(x-mu)/sd for x,mu,sd in zip(transform(row),m["mean"],m["scale"])]
    if max(map(abs,x))>15:raise ValueError("feature too distant from training scale")
    return m["bias"]+sum(w*math.prod(x[i] for i in p) for w,p in zip(m["weights"],spec(m["degree"])))


def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate JSON key")
        d[k]=v
    return d


def read(path):
    if not path.is_file():raise ValueError("expected regular JSON file")
    with path.open("rb") as f:b=f.read(65537)
    if len(b)>65536:raise ValueError("JSON exceeds 64 KiB")
    return json.loads(b,object_pairs_hook=unique)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("weights",type=Path);p.add_argument("inputs",type=Path);a=p.parse_args()
    try:print(json.dumps({"estimate_db":infer(validate(read(a.weights)),read(a.inputs)),"attribution":CREDIT}))
    except (ValueError,OSError,RecursionError) as e:p.exit(2,f"{e}\n")
