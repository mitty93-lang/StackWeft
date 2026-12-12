# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Fit a regularized shared-covariance discriminant model on frozen real data."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import platform
import struct
import numpy as np
from inference import CREDIT,SOURCE_SHA,CLASS,FEATURES,SCHEMA,load,evaluate,predict,replay

SOURCE="https://archive.ics.uci.edu/static/public/236/seeds.zip"
SEED="stackweft-seeds-split-v1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def dump(path,obj,compact=False):
    text=json.dumps(obj,ensure_ascii=True,separators=(",",":")) if compact else json.dumps(obj,indent=2,ensure_ascii=True)
    path.write_bytes((text+"\n").encode())


def data(raw_path):
    raw=raw_path.read_bytes()
    if digest(raw)!=SOURCE_SHA:
        raise ValueError("upstream data hash mismatch")
    rows={}
    source_rows=0
    for line in raw.decode("ascii").splitlines():
        vals=line.split()
        if not vals:
            continue
        source_rows+=1
        *xs,label=vals
        x=tuple(map(float,xs)); y=int(label)
        if len(x)!=7 or y not in (1,2,3) or (x in rows and rows[x]!=y):
            raise ValueError("invalid or conflicting dataset row")
        rows[x]=y
    out={k:[] for k in ("train","validation","test")}
    for label in (1,2,3):
        group=sorted((x for x,y in rows.items() if y==label),key=lambda x:digest((SEED+json.dumps(x)).encode()))
        for i,x in enumerate(group):
            part="test" if i<14 else "validation" if i<28 else "train"
            out[part].append([list(x),label])
    return out,source_rows-len(rows),source_rows


def run(raw_path,out,baseline_only):
    splits,drop,source_rows=data(raw_path)
    tr,v,t=(splits[k] for k in ("train","validation","test"))
    x=np.array([r[0] for r in tr]); y=np.array([r[1] for r in tr])
    mu=x.mean(0); sd=x.std(0); z=(x-mu)/sd
    cent=np.stack([z[y==k].mean(0) for k in (1,2,3)])
    residual=z-cent[y-1]
    cov=residual.T@residual/(len(y)-3)
    candidates=[]
    for a in ([1.0] if baseline_only else [1.0,0.10,0.02,0.005]):
        slopes=np.linalg.solve((1-a)*cov+a*np.eye(7),cent.T).T
        weights=np.column_stack((-0.5*(slopes*cent).sum(1),slopes))
        pred=(mu.tolist(),sd.tolist(),weights.tolist())
        candidates.append((a,weights,evaluate(pred,v)))
    if baseline_only:
        print(candidates[0][2])
        return
    reg,W,_=max(candidates,key=lambda r:r[2]["correct"])
    raw=struct.pack("<24f",*W.ravel())
    artifact=dict(schema=SCHEMA,attribution=CREDIT,license="MIT",dataset="https://doi.org/10.24432/C5H30K",
                  classes=CLASS,features=FEATURES,means=mu.tolist(),scales=sd.tolist(),shrinkage=reg,
                  encoding="float32-le/base64",scores=base64.b64encode(raw).decode())
    out.mkdir(parents=True,exist_ok=True)
    dump(out/"weights.json",artifact)
    packed=load(out/"weights.json")
    uncompressed=(mu.tolist(),sd.tolist(),W.tolist())
    equality=sum(predict(packed,x)==predict(uncompressed,x) for x,_ in v)
    if equality!=len(v):
        raise ValueError("coefficient packing changed validation predictions")
    split_info={}
    for k,rows in splits.items():
        p=out/(k+".json");dump(p,rows,compact=True)
        split_info[k]={"records":len(rows),"sha256":digest(p.read_bytes())}
    base=(mu.tolist(),sd.tolist(),candidates[0][1].tolist())
    receipt=dict(attribution=CREDIT,source_url=SOURCE,source_sha256=SOURCE_SHA,dataset_license="CC BY 4.0",
                 split_seed=SEED,dropped_duplicates=drop,source_rows=source_rows,splits=split_info,selected_shrinkage=reg,
                 validation_trials=[dict(shrinkage=a,metrics=v) for a,_,v in candidates],
                 scores={k:evaluate(packed,rows) for k,rows in splits.items()},baseline_test=evaluate(base,t),
                 float32_bytes=len(raw),float64_bytes=192,validation_predictions_preserved=equality,
                 weights_sha256=digest((out/"weights.json").read_bytes()),
                 environment=dict(python=platform.python_version(),numpy=np.__version__,system=platform.system(),
                                  machine=platform.machine(),compute="CPU; one BLAS thread"))
    dump(out/"evaluation.json",receipt);dump(out/"example.json",t[0][0])
    replay(out)
    print(json.dumps(receipt,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("data",type=Path)
    p.add_argument("--out",type=Path,default=Path("verified-run"));p.add_argument("--baseline-only",action="store_true")
    a=p.parse_args();run(a.data,a.out,a.baseline_only)
