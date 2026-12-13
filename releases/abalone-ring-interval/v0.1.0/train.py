"""Reproducible split-conformal Abalone benchmark. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
import os
from pathlib import Path
import platform
from zipfile import ZipFile
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import numpy as np
from inference import CREDIT,SCHEMA,FEATURES,GROUPS,basis,estimate,row,validate

SOURCE="755a6a67c5b266961a3f149ea13be2cfb6e6c727e48cee3c83bc0b4526210ee4"
MEMBER="de37cdcdcaaa50c309d514f248f7c2302a5f1f88c168905eba23fe2fbc78449f"
URL="https://archive.ics.uci.edu/static/public/1/abalone.zip"
NAMES=("train","validation","calibration","test")


def hashof(x):return hashlib.sha256(x).hexdigest()
def canonical(x):return x[0]+","+",".join(v.hex() for v in x[1:])


def load(path):
    if not path.is_file():raise ValueError("expected pinned UCI archive")
    with path.open("rb") as f:raw=f.read(2*1024*1024)
    if hashof(raw)!=SOURCE:raise ValueError("ZIP digest mismatch")
    with ZipFile(io.BytesIO(raw)) as z:d=z.read("abalone.data")
    if hashof(d)!=MEMBER:raise ValueError("data digest mismatch")
    groups={}
    ns=0
    for r in csv.reader(io.StringIO(d.decode("ascii"))):
        if len(r)!=9:raise ValueError("unexpected abalone data")
        x=tuple(row([r[0],*map(float,r[1:-1])]))
        y=int(r[-1]);ns+=1
        if not 0<y<=40:raise ValueError("unexpected ring count")
        groups.setdefault(x,set()).add(y)
    rows=[(x,next(iter(ys))) for x,ys in sorted(groups.items()) if len(ys)==1]
    return rows,dict(source=URL,license="CC BY 4.0",archive_sha256=SOURCE,member_sha256=MEMBER,
                     input_rows=ns,unique_usable=len(rows),conflicting_vectors=sum(len(y)>1 for y in groups.values()))


def split(rows):
    data={k:[] for k in NAMES}
    for x,y in rows:
        group=",".join(float(z).hex() for z in x[1:4])
        h=int(hashof(("stackweft-abalone-v1:"+group).encode())[:8],16)%20
        s=0 if h<11 else 1 if h<14 else 2 if h<17 else 3
        data[NAMES[s]].append((x,y))
    geometry=[{x[1:4] for x,y in data[k]} for k in NAMES]
    if any(s&t for i,s in enumerate(geometry) for t in geometry[i+1:]):
        raise ValueError("split geometry overlap")
    return data


def design(rows,u,s,d):return np.array([basis(list(x),u,s,d) for x,_ in rows])
def labels(rows):return np.array([y for _,y in rows])
def mae(a,y):return round(float(np.mean(np.abs(a-y))),8)


def fit(x,y,alpha):
    p=np.eye(x.shape[1]);p[0,0]=0
    return np.linalg.solve(x.T@x+alpha*p,x.T@y)


def conformal(y,guess,nominal):
    score=sorted(abs(float(a)-float(b)) for a,b in zip(y,guess))
    idx=math.ceil((len(score)+1)*nominal)
    if not 1<=idx<=len(score):raise ValueError("insufficient calibration records")
    return score[idx-1]


def result(path,out,validation_only=False):
    records,source=load(path);d=split(records)
    train,val,cal,test=(d[x] for x in NAMES)
    x=np.array([row[1:] for row,_ in train]);u=x.mean(axis=0).tolist();s=x.std(axis=0).tolist()
    y=labels(train); vy=labels(val)
    b=fit(design(train,u,s,1),y,1.0)
    results=[]
    for degree in (1,2):
        x,v=design(train,u,s,degree),design(val,u,s,degree)
        for alpha in (0.1,1.0,10.0,30.0):
            w=fit(x,y,alpha)
            results.append((mae(v@w,vy),degree,alpha,w))
    error,degree,alpha,w=min(results,key=lambda t:t[:3])
    scale=float(max(abs(w))/32760)
    q=np.rint(w/scale).astype(np.int16)
    z=design(val,u,s,degree)
    f=z@w;g=z@q*scale
    receipt=dict(attribution=CREDIT,source=source,degree=degree,alpha=alpha,
                 partitions={k:dict(records=len(part),geometry_groups=len({x[1:4] for x,_ in part}),
                    sha256=hashof("".join(f"{canonical(x)}:{y}\n" for x,y in part).encode())) for k,part in d.items()},
                 validation=dict(linear=mae(design(val,u,s,1)@b,vy),full=error,int16=mae(g,vy),max_prediction_delta=round(float(max(abs(f-g))),8)),
                 comparisons=[dict(mae=e,degree=deg,alpha=a) for e,deg,a,_ in results],
                 raw_coefficient_bytes=dict(binary64=w.size*8,int16=q.size*2),
                 runtime=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.system()+" "+platform.machine()))
    if validation_only:return receipt
    # Select width on the independent calibration split after model and scaling are frozen.
    nominal=0.9
    cz=design(cal,u,s,degree);radius=conformal(labels(cal),cz@q*scale,nominal)
    model=validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,degree=degree,mean=u,sd=s,
                        coefficients=q.tolist(),step=scale,radius=radius,nominal_coverage=nominal))
    for k in ("train","test"):
        sample=d[k]; yy=labels(sample); pred=design(sample,u,s,degree)@q*scale
        covered=np.abs(yy-pred)<=radius
        metrics=dict(records=len(yy),mae=mae(pred,yy),linear_mae=mae(design(sample,u,s,1)@b,yy),
                     median_mae=mae(np.full(len(yy),np.median(y)),yy),covered=int(covered.sum()),radius=radius)
        if k=="test":
            port=[estimate(model,list(x))["estimated_rings"] for x,_ in sample]
            if not np.allclose(port,pred,rtol=0,atol=1e-9):raise ValueError("portable predictor mismatch")
            metrics["coverage_by_group"]={g:{"total":sum(x[0]==g for x,_ in sample),
                "covered":sum(bool(a) and x[0]==g for a,(x,_) in zip(covered,sample))} for g in GROUPS}
        receipt[k]=metrics
    sample=list(test[0][0]);out.mkdir(parents=True,exist_ok=True)
    for n,value in dict(weights=model,evaluation=receipt,example=sample,**{"example-result":estimate(model,sample)}).items():
        (out/(n+".json")).write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n")
    return receipt


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("--output",type=Path,default=Path("verified-run"));p.add_argument("--validation-only",action="store_true");a=p.parse_args()
    print(json.dumps(result(a.archive,a.output,a.validation_only),indent=2))
