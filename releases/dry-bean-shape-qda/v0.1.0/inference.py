"""StackWeft Dry Bean Shape Classifier. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import json
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES="Area Perimeter MajorAxisLength MinorAxisLength AspectRation Eccentricity ConvexArea EquivDiameter Extent Solidity roundness Compactness ShapeFactor1 ShapeFactor2 ShapeFactor3 ShapeFactor4".split()
CLASSES="BARBUNYA BOMBAY CALI DERMASON HOROZ SEKER SIRA".split()
D=16
UPPER=[(i,j) for i in range(D) for j in range(i,D)]
SCHEMA="stackweft.bean.qda.v1"


def numeric(x,n,limit):
    if not isinstance(x,list) or len(x)!=n or any(type(v) not in (int,float) or not -limit<=v<=limit for v in x):
        raise ValueError(f"expected {n} bounded finite numbers")
    return x


def validate(m):
    if (not isinstance(m,dict) or set(m)!={"schema","attribution","features","classes","mean","scale","coef"}
            or (m["schema"],m["attribution"],m["features"],m["classes"])!=(SCHEMA,CREDIT,FEATURES,CLASSES)):
        raise ValueError("invalid model metadata")
    numeric(m["mean"],D,1e9)
    if any(s<=1e-15 for s in numeric(m["scale"],D,1e9)):
        raise ValueError("invalid scale")
    if not isinstance(m["coef"],list) or len(m["coef"])!=len(CLASSES):
        raise ValueError("invalid class weights")
    for row in m["coef"]:numeric(row,1+D+len(UPPER),1e9)
    return m


def classify(m,row):
    x=[(x-u)/s for x,u,s in zip(numeric(row,D,1e9),m["mean"],m["scale"])]
    terms=[1]+x+[x[i]*x[j] for i,j in UPPER]
    return CLASSES[max(range(len(CLASSES)),key=lambda c:sum(a*b for a,b in zip(m["coef"][c],terms)))]


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise ValueError("duplicate JSON key")
        result[k]=v
    return result


def read(path):
    if not path.is_file():raise ValueError("expected regular JSON file")
    with path.open("rb") as f:b=f.read(131073)
    if len(b)>131072:raise ValueError("JSON file exceeds 128 KiB")
    return json.loads(b,object_pairs_hook=unique)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path);p.add_argument("features",type=Path)
    a=p.parse_args()
    try:print(json.dumps({"class":classify(validate(read(a.weights)),read(a.features)),"attribution":CREDIT}))
    except (ValueError,OSError,RecursionError) as e:p.exit(2,f"{e}\n")
