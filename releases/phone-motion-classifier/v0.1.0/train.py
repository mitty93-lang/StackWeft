"""Train and reproduce the StackWeft phone-motion benchmark from pinned UCI data."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from sklearn.feature_selection import f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import StandardScaler
from inference import ATTR,LABELS,validate,infer

OUTER="c00b803081a5c797cd5e4b83700a9810b38d53d9d84e01917e090e1fdbc81031"
INNER="2045e435c955214b38145fb5fa00776c72814f01b203fec405152dac7d5bfeb0"
SOURCE="https://archive.ics.uci.edu/static/public/240/human+activity+recognition+using+smartphones.zip"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(p):
    with p.open("rb") as f: outer=f.read(62_000_001)
    if sha(outer)!=OUTER:raise ValueError("outer archive SHA-256 mismatch")
    with ZipFile(io.BytesIO(outer)) as z: inner=z.read("UCI HAR Dataset.zip")
    if sha(inner)!=INNER:raise ValueError("nested archive SHA-256 mismatch")
    outputs={}
    with ZipFile(io.BytesIO(inner)) as z:
        for split,n in [("train",7352),("test",2947)]:
            raw=[z.read(f"UCI HAR Dataset/{split}/{k}_{split}.txt") for k in ("X","y","subject")]
            x,y,g=[np.loadtxt(io.BytesIO(v),dtype=f) for v,f in zip(raw,(float,int,int))]
            if x.shape!=(n,561) or y.shape!=(n,) or g.shape!=(n,) or not np.isfinite(x).all() or np.max(np.abs(x))>1.00001 or set(y)!=set(range(1,7)):
                raise ValueError("unexpected data arrays")
            outputs[split]=(x,y-1,g,[sha(v) for v in raw])
        features=[line.split(maxsplit=1)[1] for line in z.read("UCI HAR Dataset/features.txt").decode().splitlines()]
    return outputs,features


def fit(x,y,k):
    values,_=f_classif(x,y)
    idx=np.sort(np.argsort(-np.nan_to_num(values,nan=-1.0),kind="stable")[:k])
    scale=StandardScaler().fit(x[:,idx])
    model=LogisticRegression(C=0.5,max_iter=1500,tol=1e-4).fit(scale.transform(x[:,idx]),y)
    if max(model.n_iter_)>=1500:raise ValueError("fit did not converge")
    coeff=model.coef_/scale.scale_
    bias=model.intercept_-coeff@scale.mean_
    return idx,coeff,bias


def metrics(y,pred):
    return {"records":len(y),"correct":int(sum(y==pred)),
            "macro_f1":round(float(f1_score(y,pred,average="macro")),8),
            "confusion":confusion_matrix(y,pred,labels=range(6)).tolist()}


def write(out,n,data):
    (out/(n+".json")).write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")


def run(p,out):
    dataset,names=load(p)
    x,y,g,raw=dataset["train"]; xt,yt,gt,rawt=dataset["test"]
    subjects=sorted(set(g.tolist())); holdout=sorted(set(gt.tolist()))
    if len(subjects)!=21 or len(holdout)!=9 or set(subjects)&set(holdout):raise ValueError("subject leakage")
    trials=[]
    for k in (64,128,256):
        scores=[]
        for train,val in GroupKFold(n_splits=4).split(x,y,g):
            if set(g[train])&set(g[val]):raise ValueError("validation subject leakage")
            idx,coef,bias=fit(x[train],y[train],k)
            scores.append(metrics(y[val],np.argmax(x[val][:,idx]@coef.T+bias,axis=1))["macro_f1"])
        trials.append({"features":k,"fold_macro_f1":scores,"mean_macro_f1":round(float(np.mean(scores)),8)})
    strongest=max(r["mean_macro_f1"] for r in trials)
    chosen=min(r["features"] for r in trials if strongest-r["mean_macro_f1"]<=.002)
    idx,a,b=fit(x,y,chosen)
    float_pred=np.argmax(xt[:,idx]@a.T+b,axis=1)
    w=validate(dict(schema="stackweft.har.v1",labels=LABELS,indices=idx.tolist(),feature_names=[names[i] for i in idx],
                    coefficients=np.round(a,5).tolist(),intercept=np.round(b,5).tolist()))
    compact=np.array([LABELS.index(infer(w,row)) for row in xt.tolist()])
    scaler=StandardScaler().fit(x)
    train=scaler.transform(x);test=scaler.transform(xt)
    centroids=np.array([train[y==i].mean(axis=0) for i in range(6)])
    base=np.argmin(((test[:,None,:]-centroids[None,:,:])**2).sum(axis=2),axis=1)
    changed=int(sum(compact!=float_pred))
    if changed>len(yt)//100:raise ValueError("compact export changes too many predictions")
    ev={"attribution":ATTR,"archives":{"source":SOURCE,"license":"CC BY 4.0","doi":"10.24432/C54S4K","outer":OUTER,"inner":INNER},
       "splits":{"train":{"records":len(y),"subjects":len(subjects),"sha256":sha("".join(raw).encode())},
                 "test":{"records":len(yt),"subjects":len(holdout),"sha256":sha("".join(rawt).encode())},"subject_overlap":0},
       "candidates":trials,"selected":chosen,"holdout":{"model":metrics(yt,compact),"unrounded":metrics(yt,float_pred),"centroid":metrics(yt,base)},
       "compression":{"rounding_decimals":5,"changed_holdout_labels":changed,"selected_features":chosen,
                      "all_features":561,"coefficient_terms":6*chosen}}
    out.mkdir(parents=True,exist_ok=True)
    for key,data in [("weights",w),("evaluation",ev),("example",xt[0].tolist()),("example-result",{"activity":LABELS[int(compact[0])]})]:
        write(out,key,data)
    return ev


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("dataset",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args(); print(json.dumps(run(a.dataset,a.out),indent=2))
