"""StackWeft Abalone historical ring-count intervals. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from itertools import combinations_with_replacement
import json
import math
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES=["group","length","diameter","height","whole","shucked","viscera","shell"]
SCHEMA="stackweft.abalone.int16.v1"
GROUPS=["F","I","M"]


def row(x):
    if (not isinstance(x,list) or len(x)!=8 or x[0] not in GROUPS or
            any(type(v) not in (int,float) or not 0<=v<=10 for v in x[1:])):
        raise ValueError("expected group F, I or M and seven finite source-scale measurements")
    return x


def basis(x,mean,sd,degree):
    g,*v=row(x)
    z=[(a-b)/s for a,b,s in zip(v,mean,sd)]
    a=z+[int(g=="F"),int(g=="I")]
    if degree==2:a+= [a[i]*a[j] for i,j in combinations_with_replacement(range(len(a)),2)]
    return [1]+a


def numeric(x,n):
    if not isinstance(x,list) or len(x)!=n or any(type(v) not in (int,float) or not -1e6<=v<=1e6 for v in x):
        raise ValueError("unexpected numeric weights or transform")


def validate(m):
    if (not isinstance(m,dict) or m.keys()!={"schema","attribution","features","degree","mean","sd","coefficients","step","radius","nominal_coverage"}
            or (m["schema"],m["attribution"],m["features"])!=(SCHEMA,CREDIT,FEATURES) or type(m["degree"]) is not int or m["degree"] not in (1,2)):
        raise ValueError("invalid model metadata")
    numeric(m["mean"],7);numeric(m["sd"],7)
    numeric([m["step"],m["radius"],m["nominal_coverage"]],3)
    if min(m["sd"])<=1e-9 or m["step"]<=0 or m["radius"]<0 or not 0<m["nominal_coverage"]<1:
        raise ValueError("invalid model scale or interval")
    c=m["coefficients"]
    if not isinstance(c,list) or len(c)!=(10 if m["degree"]==1 else 55) or any(type(w) is not int or not -32768<=w<=32767 for w in c):
        raise ValueError("invalid int16 coefficients")
    return m


def estimate(m,x):
    b=basis(x,m["mean"],m["sd"],m["degree"])
    p=m["step"]*sum(v*w for v,w in zip(b,m["coefficients"]))
    return dict(estimated_rings=p,lower_rings=p-m["radius"],upper_rings=p+m["radius"],attribution=CREDIT)


def read(path):
    if not path.is_file():raise ValueError("expected a regular JSON file")
    with path.open("rb") as f:b=f.read(65537)
    if len(b)>65536:raise ValueError("JSON file exceeds 64 KiB")
    return json.loads(b)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("weights",type=Path);p.add_argument("features",type=Path);a=p.parse_args()
    try:print(json.dumps(estimate(validate(read(a.weights)),read(a.features)),allow_nan=False))
    except (OSError,ValueError,RecursionError) as e:p.exit(2,f"{e}\n")
