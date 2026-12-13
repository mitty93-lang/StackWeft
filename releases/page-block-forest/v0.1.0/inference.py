"""StackWeft feature-only document block classification. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import json
from pathlib import Path
import struct

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.page-block-forest.v1"
FEATURES="height length area eccen p_black p_and mean_tr blackpix blackand wb_trans".split()
CLASSES=["text","horizontal-line","graphic","vertical-line","picture"]


def vector(x):
    if not isinstance(x,list) or len(x)!=10 or any(type(v) not in (int,float) or not 0<=v<=1e9 for v in x):
        raise ValueError("expected ten finite nonnegative feature values")
    return [struct.unpack("<f",struct.pack("<f",v))[0] for v in x]


def validate(model):
    if (not isinstance(model,dict) or model.keys()!={"schema","attribution","features","classes","forest","weight_encoding"}
            or (model["schema"],model["attribution"],model["features"],model["classes"],model["weight_encoding"])!=(SCHEMA,CREDIT,FEATURES,CLASSES,"uint16-leaf-probabilities")):
        raise ValueError("unexpected model metadata")
    trees=model["forest"]
    if not isinstance(trees,list) or not 1<=len(trees)<=12:raise ValueError("invalid tree count")
    for nodes in trees:
        if not isinstance(nodes,list) or not 1<=len(nodes)<=511:raise ValueError("invalid tree length")
        seen=set();pending=[0]
        while pending:
            j=pending.pop()
            if j in seen:raise ValueError("tree includes repeated edges")
            seen.add(j);n=nodes[j]
            if not isinstance(n,list):raise ValueError("invalid node")
            if len(n)==5 and all(type(x) is int and 0<=x<=65535 for x in n) and abs(sum(n)-65535)<=3:
                continue
            if len(n)!=4:raise ValueError("invalid branch or leaf")
            f,v,l,r=n
            if (type(f) is not int or not 0<=f<10 or type(v) not in (int,float)
                    or not 0<=v<=1e9 or any(type(k) is not int or not j<k<len(nodes) for k in (l,r))):
                raise ValueError("invalid branch")
            pending.extend((l,r))
        if len(seen)!=len(nodes):raise ValueError("tree has unreachable nodes")
    return model


def classify(m,row):
    x=vector(row); scores=[0]*5
    for tree in m["forest"]:
        n=tree[0]
        while len(n)==4:
            f,v,l,r=n;n=tree[l if x[f]<=v else r]
        for i,value in enumerate(n):scores[i]+=value
    return max(range(5),key=lambda i:scores[i])


def pairs(seq):
    out={}
    for k,v in seq:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(p):
    if not p.is_file():raise ValueError("expected a regular file")
    with p.open("rb") as f:b=f.read(262145)
    if len(b)>262144:raise ValueError("JSON input exceeds 256 KiB")
    return json.loads(b,object_pairs_hook=pairs)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("weights",type=Path);p.add_argument("features",type=Path);a=p.parse_args()
    try:print(json.dumps({"class":CLASSES[classify(validate(read(a.weights)),read(a.features))],"attribution":CREDIT}))
    except (ValueError,OSError,RecursionError) as e:p.exit(2,f"{e}\n")
