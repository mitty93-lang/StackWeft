# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Run the published StackWeft 8-bit digit model using only Python."""
import argparse
import base64
import gzip
import hashlib
import io
import json
import sys
from collections import Counter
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
    with path.open("rb") as stream:
        data=stream.read(limit+1)
    if len(data)>limit:raise ValueError("JSON exceeds size limit")
    return json.loads(data.decode("utf-8"),object_pairs_hook=unique)


def unpack(model):
    fields={"schema","attribution","model_id","encoding","prototype_count_per_class","labels","prototypes_base64"}
    if not isinstance(model,dict) or set(model)!=fields or model["schema"]!="stackweft.digits-u8.v1" or model["attribution"]!=ATTR:
        raise ValueError("unsupported model schema or attribution")
    if model["model_id"]!="digit-prototypes-u8-v0.1.0" or model["encoding"]!="u8-pixels-64":
        raise ValueError("unexpected model ID or encoding")
    labs=model["labels"];k=model["prototype_count_per_class"]
    if type(k) is not int or not 1<=k<=8 or not isinstance(labs,list) or len(labs)!=10*k:
        raise ValueError("invalid class or prototype count")
    if any(type(x) is not int or not 0<=x<=9 for x in labs) or Counter(labs)!={i:k for i in range(10)}:
        raise ValueError("invalid labels")
    encoded=model["prototypes_base64"]
    if not isinstance(encoded,str) or len(encoded)!=((len(labs)*64+2)//3)*4:
        raise ValueError("invalid prototype bytes")
    raw=base64.b64decode(encoded,validate=True)
    if len(raw)!=len(labs)*64:raise ValueError("invalid prototype length")
    return [(label,part,16*sum(x*x for x in part)) for i,label in enumerate(labs) for part in (raw[i*64:(i+1)*64],)]


def predict(prepared,pixels):
    if not isinstance(pixels,(list,tuple)) or len(pixels)!=64 or any(type(v) is not int or not 0<=v<=16 for v in pixels):
        raise ValueError("expected 64 integer pixel values from 0 through 16")
    return min((norm-510*sum(x*y for x,y in zip(pixels,vec)),i,label)
               for i,(label,vec,norm) in enumerate(prepared))[2]


def evaluation_rows(packet):
    with packet.open("rb") as stream:enc=stream.read(250001)
    if len(enc)>250000:raise ValueError("evaluation packet is too large")
    gz=base64.b64decode(enc.strip(),validate=True)
    with gzip.GzipFile(fileobj=io.BytesIO(gz)) as stream:
        raw=stream.read(500001)
    if len(raw)>500000 or hashlib.sha256(raw).hexdigest()!=TEST_SHA:
        raise ValueError("evaluation packet differs from recorded UCI test bytes")
    for line in raw.decode("ascii").splitlines():
        row=[int(v) for v in line.split(",")]
        if len(row)!=65 or not 0<=row[-1]<=9:raise ValueError("invalid UCI test row")
        yield row[:-1],row[-1]


def evaluate(model,packet):
    prep=unpack(model);mat=[[0]*10 for _ in range(10)]
    for x,y in evaluation_rows(packet):
        mat[y][predict(prep,x)]+=1
    return {"correct":sum(mat[i][i] for i in range(10)),"total":sum(map(sum,mat)),"confusion_actual_first":mat}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path)
    s=p.add_subparsers(dest="action",required=True)
    z=s.add_parser("predict");z.add_argument("pixels",type=Path)
    z=s.add_parser("evaluate");z.add_argument("packet",type=Path)
    a=p.parse_args()
    try:
        m=read_json(a.weights,32000)
        result=(evaluate(m,a.packet) if a.action=="evaluate" else
                {"digit":predict(unpack(m),read_json(a.pixels,1024))})
    except (OSError,ValueError,TypeError,EOFError) as e:
        print(f"inference error: {e}",file=sys.stderr);return 2
    print(json.dumps(result,sort_keys=True));return 0

if __name__=="__main__":sys.exit(main())
