"""StackWeft WeftCart Session Score. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
from bisect import bisect_right
import argparse
import json
import math
from pathlib import Path
import sys

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
KEYS=("Administrative","Administrative_Duration","Informational","Informational_Duration",
      "ProductRelated","ProductRelated_Duration")


def read(p):
    with Path(p).open("rb") as f:b=f.read(1_000_001)
    if len(b)>1_000_000:raise ValueError("JSON input exceeds 1 MB")
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)


def vector(x):
    if type(x) is not dict or set(x)!=set(KEYS):raise ValueError("expected the six documented session features")
    v=[]
    for k in KEYS:
        n=x[k];duration=k.endswith("_Duration")
        if (type(n) not in (float,int) or not 0<=n<=(86400 if duration else 100_000)
            or not duration and int(n)!=n):
            raise ValueError(f"invalid numeric field: {k}")
        v.append(float(n))
    return v


def validate(m):
    if (type(m) is not dict or set(m)!={"schema","features","intercept_q","breakpoints","weights_q","scale"}
        or m["schema"]!="stackweft.session-score.v1" or m["features"]!=list(KEYS) or m["scale"]!=100_000):
        raise ValueError("unexpected weights schema")
    if type(m["intercept_q"]) is not int or abs(m["intercept_q"])>10**9:raise ValueError("invalid intercept")
    if type(m["breakpoints"]) is not list or type(m["weights_q"]) is not list or len(m["breakpoints"])!=6 or len(m["weights_q"])!=6:
        raise ValueError("invalid weights dimensions")
    for cut,weights in zip(m["breakpoints"],m["weights_q"]):
        if (type(cut) is not list or len(cut)>31 or any(type(v) not in (int,float) or not 0<=v<=100_000 for v in cut)
            or sorted(set(cut))!=cut or type(weights) is not list or len(weights)!=len(cut)+1
            or any(type(v) is not int or abs(v)>10**9 for v in weights)):
            raise ValueError("invalid bins or coefficients")
    return m


def probability(m,x):
    v=vector(x)
    s=(m["intercept_q"]+sum(w[bisect_right(c,n)] for w,c,n in zip(m["weights_q"],m["breakpoints"],v)))/m["scale"]
    # Numerically stable sigmoid for extreme approved inputs.
    if s>=0:return 1/(1+math.exp(-s))
    z=math.exp(s)
    return z/(1+z)


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights");p.add_argument("input")
    a=p.parse_args()
    try:
        y=probability(validate(read(a.weights)),read(a.input))
        print(json.dumps({"conversion_score":round(y,8)}))
    except (ValueError,TypeError,OSError,RecursionError) as e:p.exit(2,f"{e}\n")


if __name__=="__main__":
    main()
