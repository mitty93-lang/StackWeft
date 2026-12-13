"""StackWeft Steel Fault Triage. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import json
from pathlib import Path
import struct
import sys

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.steel-fault-triage.v1"
FEATURES=['X_Minimum', 'X_Maximum', 'Y_Minimum', 'Y_Maximum', 'Pixels_Areas', 'X_Perimeter', 'Y_Perimeter', 'Sum_of_Luminosity', 'Minimum_of_Luminosity', 'Maximum_of_Luminosity', 'Length_of_Conveyer', 'TypeOfSteel_A300', 'TypeOfSteel_A400', 'Steel_Plate_Thickness', 'Edges_Index', 'Empty_Index', 'Square_Index', 'Outside_X_Index', 'Edges_X_Index', 'Edges_Y_Index', 'Outside_Global_Index', 'LogOfAreas', 'Log_X_Index', 'Log_Y_Index', 'Orientation_Index', 'Luminosity_Index', 'SigmoidOfAreas']
CLASSES=['Pastry', 'Z_Scratch', 'K_Scatch', 'Stains', 'Dirtiness', 'Bumps', 'Other_Faults']


def vector(x):
    if not isinstance(x,list) or len(x)!=27 or any(type(v) not in (int,float) or not -1e12<=v<=1e12 for v in x):
        raise ValueError("expected 27 finite feature values")
    return [struct.unpack("<f",struct.pack("<f",v))[0] for v in x]


def validate(model):
    if (not isinstance(model,dict) or model.keys()!={"schema","attribution","features","classes","forest","weight_encoding"}
            or (model["schema"],model["attribution"],model["features"],model["classes"],model["weight_encoding"])!=(SCHEMA,CREDIT,FEATURES,CLASSES,"uint16-leaf-probabilities")):
        raise ValueError("unexpected model metadata")
    trees=model["forest"]
    if not isinstance(trees,list) or not 1<=len(trees)<=19:raise ValueError("invalid tree count")
    for nodes in trees:
        if not isinstance(nodes,list) or not 1<=len(nodes)<=1023:raise ValueError("invalid tree length")
        seen=set();pending=[0]
        while pending:
            j=pending.pop()
            if j in seen:raise ValueError("tree includes repeated edges")
            seen.add(j);n=nodes[j]
            if not isinstance(n,list):raise ValueError("invalid node")
            if len(n)==7 and all(type(x) is int and 0<=x<=65535 for x in n) and abs(sum(n)-65535)<=4:
                continue
            if len(n)!=4:raise ValueError("invalid branch or leaf")
            f,v,l,r=n
            if (type(f) is not int or not 0<=f<27 or type(v) not in (int,float)
                    or not -1e12<=v<=1e12 or any(type(k) is not int or not j<k<len(nodes) for k in (l,r))):
                raise ValueError("invalid branch")
            pending.extend((l,r))
        if len(seen)!=len(nodes):raise ValueError("tree has unreachable nodes")
    return model


def predict(m,row,minimum_margin=0):
    x=vector(row); scores=[0]*7
    for tree in m["forest"]:
        n=tree[0]
        while len(n)==4:
            f,v,l,r=n;n=tree[l if x[f]<=v else r]
        for i,value in enumerate(n):scores[i]+=value
    ranked=sorted(range(7),key=lambda i:scores[i],reverse=True)
    margin=(scores[ranked[0]]-scores[ranked[1]])/(65535*len(m["forest"]))
    return {"class":CLASSES[ranked[0]],"margin":round(margin,8),
            "decision":"review" if margin<minimum_margin else "ranked"}


def pairs(seq):
    out={}
    for k,v in seq:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(p):
    if not p.is_file():raise ValueError("expected a regular file")
    with p.open("rb") as f:b=f.read(1048577)
    if len(b)>1048576:raise ValueError("JSON input exceeds 1 MiB")
    return json.loads(b,object_pairs_hook=pairs)


if __name__=="__main__":
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path)
    p.add_argument("features",type=Path)
    p.add_argument("--min-margin",type=float,default=0.10)
    a=p.parse_args()
    try:
        if not 0<=a.min_margin<=1:raise ValueError("minimum margin must lie in [0,1]")
        print(json.dumps(predict(validate(read(a.weights)),read(a.features),a.min_margin),sort_keys=True))
    except (ValueError,TypeError,OSError,RecursionError) as e:p.exit(2,f"{e}\n")
