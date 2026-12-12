# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Run the published StackWeft 16-bit neural digit model using only Python."""
import argparse
import base64
import gzip
import hashlib
import io
import math
import struct
import json
import sys
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
TEST_SHA="6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key: "+k)
        out[k]=v
    return out


def read_json(path,limit):
    if not path.is_file():raise ValueError("input must be a regular file")
    with path.open("rb") as stream:
        data=stream.read(limit+1)
    if len(data)>limit:raise ValueError("JSON exceeds size limit")
    return json.loads(data.decode("utf-8"),object_pairs_hook=unique)


SIZES=(64*48,48,48*10,10)


def unpack(model):
    fields={"schema","attribution","model_id","tensors"}
    if (not isinstance(model,dict) or set(model)!=fields or model["schema"]!="stackweft.digit-mlp-q16.v1"
        or model["model_id"]!="digit-mlp-q16-v0.1.0" or model["attribution"]!=ATTR):
        raise ValueError("unexpected model format")
    tensors=model["tensors"]
    if not isinstance(tensors,list) or len(tensors)!=4:
        raise ValueError("expected four tensors")
    weights=[]
    for t,n in zip(tensors,SIZES):
        if not isinstance(t,dict) or set(t)!={"scale","values"}:
            raise ValueError("invalid tensor fields")
        s,data=t["scale"],t["values"]
        if type(s) not in (int,float) or not 0<s<=1 or not isinstance(data,str) or len(data)!=((2*n+2)//3)*4:
            raise ValueError("invalid tensor scale or encoding")
        raw=base64.b64decode(data,validate=True)
        if len(raw)!=2*n:
            raise ValueError("invalid tensor byte count")
        weights.append(tuple(s*x for x in struct.unpack("<"+"h"*n,raw)))
    w,b,v,c=weights
    return tuple(zip(*(w[k:k+48] for k in range(0,len(w),48)))),b,tuple(zip(*(v[k:k+10] for k in range(0,len(v),10)))),c


def predict(prepared,pixels):
    if not isinstance(pixels,(list,tuple)) or len(pixels)!=64 or any(type(v) is not int or not 0<=v<=16 for v in pixels):
        raise ValueError("expected 64 integer pixel values from 0 through 16")
    w,b,v,c=prepared
    hidden=[math.tanh(bi+sum(a*x for a,x in zip(row,pixels))/16) for row,bi in zip(w,b)]
    logits=[ci+sum(a*x for a,x in zip(row,hidden)) for row,ci in zip(v,c)]
    return max(range(10),key=logits.__getitem__)


def evaluation_rows(packet):
    if not packet.is_file():
        raise ValueError("evaluation packet must be a regular file")
    with packet.open("rb") as stream:
        encoded=stream.read(250001)
    if len(encoded)>250000:
        raise ValueError("evaluation packet exceeds size limit")
    compressed=base64.b64decode(encoded.strip(),validate=True)
    with gzip.GzipFile(fileobj=io.BytesIO(compressed)) as stream:
        raw=stream.read(500001)
    if len(raw)>500000 or hashlib.sha256(raw).hexdigest()!=TEST_SHA:
        raise ValueError("evaluation packet does not match pinned UCI bytes")
    rows={}
    for line in raw.decode("ascii").splitlines():
        row=[int(v) for v in line.split(",")]
        if len(row)!=65 or not 0<=row[-1]<=9 or min(row[:-1])<0 or max(row[:-1])>16:
            raise ValueError("invalid UCI row")
        key=tuple(row[:-1])
        if key in rows:
            raise ValueError("duplicate held-out row")
        rows[key]=row[-1]
    return rows


def fingerprint(rows):
    return hashlib.sha256(json.dumps(sorted(rows.items()),separators=(",",":")).encode()).hexdigest()


def evaluate(model,packet):
    prep=unpack(model);mat=[[0]*10 for _ in range(10)]
    rows=evaluation_rows(packet)
    for x,y in rows.items():
        mat[y][predict(prep,x)]+=1
    return {"correct":sum(mat[i][i] for i in range(10)),"total":len(rows),"confusion_actual_first":mat}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path)
    s=p.add_subparsers(dest="action",required=True)
    s.add_parser("predict").add_argument("pixels",type=Path)
    s.add_parser("evaluate").add_argument("packet",type=Path)
    a=p.parse_args()
    try:
        model=read_json(a.weights,32768)
        result=evaluate(model,a.packet) if a.action=="evaluate" else {"digit":predict(unpack(model),read_json(a.pixels,1024))}
    except (OSError,ValueError,TypeError,ArithmeticError,EOFError,RecursionError) as e:
        print(f"inference error: {e}",file=sys.stderr)
        return 2
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
