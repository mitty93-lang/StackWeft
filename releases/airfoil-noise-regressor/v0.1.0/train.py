"""Reproduce the StackWeft Airfoil Noise benchmark. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
from zipfile import ZipFile
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import numpy as np
from inference import CREDIT,FEATURES,SCHEMA,infer,spec,transform,validate
URL="https://archive.ics.uci.edu/static/public/291/airfoil+self+noise.zip"
SOURCE="5c7767ba53ad827d3f48ba1eb9434117f4892df8f10bc4c99e118a9e8a7ae07c"
DATA="74c75fd71783f1e6b71f8a622b993dc592897a97cd689c5090a07147a1b097b3"
SPLITS=("train","validation","test")


def sha(b):return hashlib.sha256(b).hexdigest()
def encode(x):return ",".join(v.hex() for v in x)


def load(path):
    if not path.is_file():raise ValueError("expected pinned UCI archive")
    with path.open("rb") as f: raw=f.read(2*1024*1024)
    if sha(raw)!=SOURCE:raise ValueError("archive SHA-256 changed")
    with ZipFile(io.BytesIO(raw)) as z: data=z.read("airfoil_self_noise.dat")
    if sha(data)!=DATA:raise ValueError("member SHA-256 changed")
    groups={}
    n=0
    for line in data.decode("ascii").splitlines():
        if not line.strip():continue
        *x,y=map(float,line.split())
        transform(x)
        if not 0<=y<=200:raise ValueError("invalid target")
        n+=1;groups.setdefault(tuple(x),set()).add(y)
    rows=[(x,next(iter(ys))) for x,ys in sorted(groups.items()) if len(ys)==1]
    return rows,n,sum(len(ys)>1 for ys in groups.values())


def split(rows):
    parts={k:[] for k in SPLITS}
    for x,y in rows:
        k=int(sha(("stackweft-airfoil-v1:"+encode(x[1:4])).encode())[:8],16)%10
        parts[SPLITS[0 if k<6 else 1 if k<8 else 2]].append((x,y))
    settings=[{x[1:4] for x,_ in parts[k]} for k in SPLITS]
    if settings[0]&settings[1] or settings[1]&settings[2] or settings[0]&settings[2]:
        raise ValueError("overlapping experimental settings")
    return parts,settings


def xy(rows):return np.array([transform(list(x)) for x,_ in rows]),np.array([y for _,y in rows])


def features(x,degree):
    return np.column_stack([np.prod(x[:,list(term)],axis=1) for term in spec(degree)])


def fit(x,y,a):
    xm=x.mean(axis=0); b=y.mean()
    v=x-xm
    w=np.linalg.solve(v.T@v+a*np.eye(x.shape[1]),v.T@(y-b))
    return w,float(b-xm@w)


def errors(v,y):
    d=v-y
    return dict(records=len(y),mae=round(float(np.mean(np.abs(d))),8),rmse=round(float(np.sqrt(np.mean(d*d))),8))


def run(path,out,validation_only=False):
    rows,raw,conflicts=load(path); parts,settings=split(rows)
    xt,yt=xy(parts["train"]); xv,yv=xy(parts["validation"])
    m,s=xt.mean(axis=0),xt.std(axis=0)
    xt,xv=(xt-m)/s,(xv-m)/s
    w0,b0=fit(features(xt,1),yt,1.0)
    results=[]
    for deg in (2,3,4):
        t,v=features(xt,deg),features(xv,deg)
        for alpha in (0.03,0.3,3.0,30.0):
            w,b=fit(t,yt,alpha)
            results.append((errors(v@w+b,yv),deg,alpha,w,b))
    chosen,deg,alpha,w,b=min(results,key=lambda row:(row[0]["mae"],row[1],row[2]))
    q=w.astype(np.float32).astype(np.float64); qb=float(np.float32(b))
    val=features(xv,deg)
    r=dict(attribution=CREDIT,source=dict(url=URL,license="CC BY 4.0",archive_sha256=SOURCE,member_sha256=DATA,rows=raw,
               unique_usable=len(rows),conflicting_groups=conflicts),degree=deg,regularization=alpha,
           split={k:dict(records=len(parts[k]),settings=len(g),sha256=sha("".join(f"{encode(x)}:{y.hex()}\n" for x,y in parts[k]).encode())) for k,g in zip(SPLITS,settings)},
           validation={"linear":errors(features(xv,1)@w0+b0,yv),"float64":chosen,"float32":errors(val@q+qb,yv),
                       "max_delta_db":round(float(np.max(np.abs((val@w+b)-(val@q+qb)))),8)},
           candidates=[dict(degree=d,alpha=a,**metric) for metric,d,a,_,_ in results],
           raw_coefficient_bytes={"binary32":int((q.size+1)*4),"binary64":int((w.size+1)*8)},
           runtime=dict(numpy=np.__version__,python=platform.python_version(),platform=platform.system()+" "+platform.machine()))
    if validation_only:return r
    model=validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,degree=deg,mean=m.tolist(),scale=s.tolist(),weights=q.tolist(),bias=qb))
    for k in ("train","test"):
        x,y=xy(parts[k]); v=(x-m)/s
        r[k]={"float32":errors(features(v,deg)@q+qb,y),"linear":errors(features(v,1)@w0+b0,y),"median":errors(np.full(len(y),np.median(yt)),y)}
        if k=="test":
            portable=[infer(model,list(inputs)) for inputs,_ in parts[k]]
            if not np.allclose(portable,features(v,deg)@q+qb,rtol=0,atol=1e-8):raise ValueError("portable inference mismatch")
    fixture=list(parts["test"][0][0])
    out.mkdir(parents=True,exist_ok=True)
    for n,value in dict(weights=model,example=fixture,evaluation=r,**{"example-result":{"estimate_db":infer(model,fixture),"attribution":CREDIT}}).items():
        (out/(n+".json")).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n")
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("--output",type=Path,default=Path("verified-run"));p.add_argument("--validation-only",action="store_true");a=p.parse_args()
    print(json.dumps(run(a.archive,a.output,a.validation_only),indent=2))
