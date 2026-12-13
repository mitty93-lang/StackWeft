"""StackWeft Phone Motion Classifier. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import json
import math
from pathlib import Path
import sys

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
LABELS=["walking","walking_upstairs","walking_downstairs","sitting","standing","laying"]
LENGTH=561


def read(path):
    with Path(path).open("rb") as f:
        raw=f.read(1_000_001)
    if len(raw)>1_000_000: raise ValueError("JSON exceeds 1 MB")
    return json.loads(raw)


def finite(number,bound):
    return type(number) in (int,float) and -bound<=number<=bound


def validate(m):
    if type(m) is not dict or m.get("schema")!="stackweft.har.v1" or m.get("labels")!=LABELS:
        raise ValueError("wrong model schema")
    idx=m.get("indices")
    if type(idx) is not list or not 1<=len(idx)<=LENGTH or any(type(i) is not int or not 0<=i<LENGTH for i in idx) or sorted(set(idx))!=idx:
        raise ValueError("invalid feature indices")
    for key,size in (("intercept",6),):
        a=m.get(key)
        if type(a) is not list or len(a)!=size or not all(finite(x,1e7) for x in a):raise ValueError("invalid intercept")
    co=m.get("coefficients")
    if type(co) is not list or len(co)!=6 or any(type(a) is not list or len(a)!=len(idx) or not all(finite(x,1e7) for x in a) for a in co):
        raise ValueError("invalid coefficient matrix")
    return m


def infer(m,x):
    if type(x) is not list or len(x)!=LENGTH or not all(finite(k,1.00001) for k in x):
        raise ValueError("expected exactly 561 finite UCI-normalized features")
    v=[x[i] for i in m["indices"]]
    scores=[math.fsum(a*b for a,b in zip(row,v))+k for row,k in zip(m["coefficients"],m["intercept"])]
    return LABELS[max(range(6),key=scores.__getitem__)]


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights");p.add_argument("input")
    a=p.parse_args()
    try:
        label=infer(validate(read(a.weights)),read(a.input))
    except (OSError,ValueError,TypeError,RecursionError) as err:
        p.exit(2,f"{err}\n")
    print(json.dumps({"activity":label}))


if __name__=="__main__":
    main()
