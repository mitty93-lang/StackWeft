# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Portable discriminant inference for the UCI Seeds benchmark."""
import argparse
import base64
import hashlib
import json
import math
from pathlib import Path
import struct

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SOURCE_SHA="1f3f83c0d8485ae9148061389d19628607e3f5660e3d6f40ec9102fb398bb12f"
CLASS=["Kama","Rosa","Canadian"]
FEATURES=["area","perimeter","compactness","length","width","asymmetry","groove_length"]
SCHEMA="stackweft.seeds-discriminant.v1"
DIR=Path(__file__).resolve().parent


def unique(items):
    result={}
    for k,v in items:
        if k in result:
            raise ValueError("duplicate JSON property")
        result[k]=v
    return result


def read(path,limit=65536):
    with Path(path).open("rb") as f:
        b=f.read(limit+1)
    if len(b)>limit:
        raise ValueError("input exceeds size limit")
    return json.loads(b.decode("utf-8"),object_pairs_hook=unique)


def finite(x):
    return type(x) in (int,float) and abs(x)<1e5 and math.isfinite(x)


def load(path):
    m=read(path)
    if (not isinstance(m,dict) or m.get("schema")!=SCHEMA or m.get("attribution")!=CREDIT
            or m.get("classes")!=CLASS or m.get("features")!=FEATURES or m.get("encoding")!="float32-le/base64"):
        raise ValueError("unsupported model metadata")
    centers,scales=m.get("means"),m.get("scales")
    if not all(isinstance(s,list) and len(s)==7 and all(finite(y) for y in s) for s in (centers,scales)) or min(scales)<1e-6:
        raise ValueError("invalid feature normalization")
    raw=base64.b64decode(m["scores"],validate=True)
    if len(raw)!=96:
        raise ValueError("expected 24 serialized coefficients")
    vals=struct.unpack("<24f",raw)
    if not all(finite(v) for v in vals):
        raise ValueError("invalid score coefficients")
    return centers,scales,[vals[j:j+8] for j in range(0,24,8)]


def predict(model,features):
    if (not isinstance(features,list) or len(features)!=7 or not all(finite(v) for v in features)
            or not all(v>0 for v in features) or not 0<features[2]<=1):
        raise ValueError("expected seven positive kernel measurements with compactness at most one")
    means,scales,weights=model
    v=[1.0,*[(x-m)/s for x,m,s in zip(features,means,scales)]]
    return max(range(3),key=lambda k:math.fsum(x*c for x,c in zip(v,weights[k])))+1


def evaluate(model,rows):
    table=[[0]*3 for _ in range(3)]
    for x,y in rows:
        if type(y) is not int or y not in (1,2,3):
            raise ValueError("unknown class label")
        table[y-1][predict(model,x)-1]+=1
    return {"records":len(rows),"correct":sum(table[i][i] for i in range(3)),"confusion":table}


def replay(folder):
    model_path=folder/"weights.json"
    receipt=read(folder/"evaluation.json")
    if (receipt["source_sha256"]!=SOURCE_SHA or receipt["attribution"]!=CREDIT
            or hashlib.sha256(model_path.read_bytes()).hexdigest()!=receipt["weights_sha256"]):
        raise ValueError("model provenance changed")
    model=load(model_path)
    seen=set(); out={}
    for part in ("train","validation","test"):
        p=folder/(part+".json")
        raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=receipt["splits"][part]["sha256"]:
            raise ValueError("split digest changed")
        rows=read(p)
        for x,y in rows:
            if tuple(x) in seen:
                raise ValueError("duplicate feature vector across splits")
            seen.add(tuple(x))
        val=evaluate(model,rows)
        if val!=receipt["scores"][part]:
            raise ValueError("replay results differ")
        out[part]=val
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path)
    p.add_argument("input",type=Path)
    a=p.parse_args()
    try:
        label=predict(load(a.weights),read(a.input))
        print(json.dumps({"label":label,"variety":CLASS[label-1]}))
    except (OSError,TypeError,ValueError,KeyError,RecursionError) as e:
        p.exit(2,f"inference error: {e}\n")


if __name__=="__main__":
    main()
