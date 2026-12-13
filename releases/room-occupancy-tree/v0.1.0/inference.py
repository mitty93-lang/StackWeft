"""StackWeft aggregate room occupancy benchmark. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import json
import struct
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.room-tree.v1"
FEATURES=["S1_Light","S2_Light","S3_Light","S4_Light","S5_CO2","S5_CO2_Slope"]


def data(row):
    if (not isinstance(row,list) or len(row)!=6 or any(
            type(v) not in (int,float) or not -1e6<=v<=1e6 for v in row) or min(row[:5])<0):
        raise ValueError("expected four light levels, CO2 and CO2 slope as bounded numbers")
    return [struct.unpack("<f",struct.pack("<f",v))[0] for v in row]


def validate(m):
    if not isinstance(m,dict) or m.keys()!={"schema","attribution","features","nodes"} or (m["schema"],m["attribution"],m["features"])!=(SCHEMA,CREDIT,FEATURES):
        raise ValueError("unexpected model metadata")
    nodes=m["nodes"]
    if not isinstance(nodes,list) or not 1<=len(nodes)<=255:raise ValueError("invalid node count")
    visited=set()
    todo=[0]
    while todo:
        i=todo.pop()
        if i in visited:raise ValueError("tree has a repeated child or cycle")
        visited.add(i); n=nodes[i]
        if not isinstance(n,list):raise ValueError("invalid node")
        if len(n)==1 and type(n[0]) is int and n[0] in (0,1):continue
        if len(n)!=4:raise ValueError("invalid node")
        f,v,l,r=n
        if (type(f) is not int or not 0<=f<6 or type(v) not in (int,float)
                or not -1e6<=v<=1e6 or any(type(b) is not int or not i<b<len(nodes) for b in (l,r))):
            raise ValueError("invalid split")
        todo.extend((l,r))
    if len(visited)!=len(nodes):raise ValueError("unreachable tree node")
    return m


def classify(m,row):
    x=data(row); i=0
    while len(m["nodes"][i])==4:
        f,v,l,r=m["nodes"][i]
        i=l if x[f]<=v else r
    return m["nodes"][i][0]


def unique(seq):
    out={}
    for k,v in seq:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(p):
    if not p.is_file():raise ValueError("input must be a regular file")
    with p.open("rb") as f:b=f.read(65537)
    if len(b)>65536:raise ValueError("JSON exceeds 64 KiB")
    return json.loads(b,object_pairs_hook=unique)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("weights",type=Path);p.add_argument("features",type=Path);a=p.parse_args()
    try:print(json.dumps({"occupied":bool(classify(validate(read(a.weights)),read(a.features))),"attribution":CREDIT}))
    except (ValueError,OSError,RecursionError) as exc:p.exit(2,f"{exc}\n")
