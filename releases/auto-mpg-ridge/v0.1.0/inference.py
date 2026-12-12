# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Load complete portable Auto MPG weights and make predictions offline."""
import argparse
import base64
import json
import math
from pathlib import Path
import struct

CREDIT = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES = ("cylinders","displacement","horsepower","weight","acceleration","model_year","origin")
DATA_SHA256 = "48b830e11feee5572525f8f1691ddb9d38d3d7b7063edcd8fca672c2a5e17d8d"
SCHEMA = "stackweft.auto-mpg-regression.v1"


def finite(value):
    return type(value) in (int,float) and abs(value)<=1e9 and math.isfinite(value)


def vector(x, means, scales, degree):
    if not isinstance(x,list) or len(x)!=len(FEATURES) or not all(finite(v) for v in x):
        raise ValueError("expected seven finite numeric features")
    cyl, disp, hp, weight, accel, year, origin=x
    if (cyl not in (3,4,5,6,8) or not (0<disp<=500 and 0<hp<=300 and 0<weight<=6500 and 0<accel<=30)
            or not 70<=year<=82 or int(year)!=year or origin not in (1,2,3)):
        raise ValueError("input outside supported historical range")
    z=[(a-b)/c for a,b,c in zip(x[:6],means,scales)] + [float(origin==2),float(origin==3)]
    return [1.0,*z]+([z[i]*z[j] for i in range(len(z)) for j in range(i,len(z))] if degree==2 else [])


def pairs(items):
    out={}
    for k,v in items:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def load_json(path,limit=65536):
    with Path(path).open("rb") as f:
        raw=f.read(limit+1)
    if len(raw)>limit:
        raise ValueError("JSON exceeds input limit")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs)


def load(path):
    w=load_json(path)
    if (not isinstance(w,dict) or w.get("schema")!=SCHEMA or w.get("features")!=list(FEATURES)
            or w.get("attribution")!=CREDIT or w.get("encoding")!="float32-le/base64"):
        raise ValueError("unsupported weight metadata")
    degree=w.get("degree")
    if type(degree) is not int or degree not in (1,2):
        raise ValueError("invalid polynomial degree")
    means,scales=w.get("means"),w.get("scales")
    if (not isinstance(means,list) or not isinstance(scales,list) or len(means)!=6 or len(scales)!=6
            or not all(finite(v) for v in means) or not all(finite(v) and v>=1e-6 for v in scales)):
        raise ValueError("invalid encoder parameters")
    raw=base64.b64decode(w["coefficients"],validate=True)
    size=9 if degree==1 else 45
    if len(raw)!=size*4:
        raise ValueError("invalid coefficient count")
    coef=struct.unpack("<"+"f"*size,raw)
    if not all(finite(v) for v in coef):
        raise ValueError("invalid coefficient value")
    return means,scales,degree,coef


def predict(w,x):
    means,scales,degree,coef=w
    return math.fsum(a*b for a,b in zip(vector(x,means,scales,degree),coef))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights",type=Path)
    parser.add_argument("input",type=Path)
    a=parser.parse_args()
    try:
        print(json.dumps({"predicted_mpg":round(predict(load(a.weights),load_json(a.input)),6)}))
    except (OSError,TypeError,KeyError,ValueError,RecursionError) as e:
        parser.exit(2,f"inference error: {e}\n")


if __name__=="__main__":
    main()
