"""Train the StackWeft WeftCart Session Score on documented UCI session aggregates."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score,brier_score_loss,roc_auc_score
from sklearn.preprocessing import StandardScaler
from inference import ATTR,KEYS,probability,validate,vector

URL="https://archive.ics.uci.edu/static/public/468/online+shoppers+purchasing+intention+dataset.zip"
SHA="2972e6184d3ad7beaaa831d9fc2b059dc3ee29df69d1ec593c466a5cd8485d14"
ORDER={"Feb":2,"Mar":3,"May":5,"June":6,"Jul":7,"Aug":8,"Sep":9,"Oct":10,"Nov":11,"Dec":12}
PARTS=("train","validation","test")
SCALE=100000

def sha(x):return hashlib.sha256(x).hexdigest()


def load(path):
    with path.open("rb") as f:b=f.read(2_500_001)
    if sha(b)!=SHA:raise ValueError("UCI archive SHA-256 mismatch")
    with ZipFile(io.BytesIO(b)) as z: data=z.read("online_shoppers_intention.csv")
    rows=[]; latest={}
    for i,r in enumerate(csv.DictReader(io.StringIO(data.decode("utf-8"))),1):
        month=r["Month"];m=ORDER[month];part=0 if m<=8 else 1 if m<=10 else 2
        vals=tuple(vector({k:float(r[k]) for k in KEYS}))
        if r["Revenue"] not in ("TRUE","FALSE"):raise ValueError("unrecognized UCI label")
        y=r["Revenue"]=="TRUE"
        rows.append((part,i,month,vals,int(y)))
        latest[vals]=max(part,latest.get(vals,0))
    d={k:[] for k in PARTS}
    for part,i,month,vals,y in rows:
        if latest[vals]==part:d[PARTS[part]].append((i,month,vals,y))
    if len(rows)!=12330 or any(not q for q in d.values()):raise ValueError("unexpected row count or empty split")
    return d,sha(data),len(rows)-sum(map(len,d.values()))


def table(rows):
    return np.array([r[2] for r in rows]),np.array([r[3] for r in rows])


def metric(y,p):
    return {"records":len(y),"purchases":int(y.sum()),"average_precision":round(float(average_precision_score(y,p)),8),
            "roc_auc":round(float(roc_auc_score(y,p)),8),"brier":round(float(brier_score_loss(y,p)),8)}


def design(x,cut):
    blocks=[]
    for i,c in enumerate(cut):
        idx=np.searchsorted(c,x[:,i],side="right")
        blocks.append(np.eye(len(c)+1)[idx])
    return np.concatenate(blocks,axis=1)


def train(path,out):
    d,csvsha,removed=load(path);x,y=table(d["train"]);v,vy=table(d["validation"])
    scaler=StandardScaler().fit(np.log1p(x))
    base=LogisticRegression(C=1,max_iter=900,random_state=33).fit(scaler.transform(np.log1p(x)),y)
    trials=[]
    for bins in (4,8,12,16):
        cut=[sorted({float(i) for i in np.quantile(x[:,j],np.linspace(0,1,bins+1)[1:-1])
                     if x[:,j].min()<i<x[:,j].max()}) for j in range(x.shape[1])]
        model=LogisticRegression(C=1,max_iter=900,random_state=33).fit(design(x,cut),y)
        if max(model.n_iter_)>=900:raise ValueError("model did not converge")
        scores=metric(vy,model.predict_proba(design(v,cut))[:,1])
        trials.append((scores["brier"],bins,cut,model,scores))
    _,bins,cut,model,_=min(trials,key=lambda item:item[:2])
    weights=[];start=0
    for c in cut:
        n=len(c)+1;weights.append(np.rint(model.coef_[0,start:start+n]*SCALE).astype(int).tolist());start+=n
    package=validate({"schema":"stackweft.session-score.v1","features":list(KEYS),"intercept_q":round(float(model.intercept_[0])*SCALE),
                      "breakpoints":cut,"weights_q":weights,"scale":SCALE})
    metrics={}
    for part in ("validation","test"):
        xx,yy=table(d[part])
        pred=np.array([probability(package,dict(zip(KEYS,r))) for r in xx.tolist()])
        raw=model.predict_proba(design(xx,cut))[:,1]
        delta=round(float(np.max(np.abs(raw-pred))),10)
        if delta>0.00002:raise ValueError("compact score drift exceeds bound")
        metrics[part]={"compact":metric(yy,pred),"unrounded":metric(yy,raw),
                       "log_linear":metric(yy,base.predict_proba(scaler.transform(np.log1p(xx)))[:,1]),
                       "constant":metric(yy,np.full(len(yy),y.mean())),"max_score_delta":delta}
    example=dict(zip(KEYS,d["test"][0][2]))
    receipt={"source":{"url":URL,"doi":"10.24432/C5F88Q","archive_sha256":SHA,"csv_sha256":csvsha,"license":"CC BY 4.0"},
         "splits":{k:{"records":len(v),"months":dict(Counter(r[1] for r in v)),
                      "sha256":sha(json.dumps(v,separators=(",",":")).encode())} for k,v in d.items()},
         "excluded_cross_partition_duplicates":removed,"bins_selected":bins,
         "candidates":[{"bins":b,"validation":s} for _,b,_,_,s in trials],"results":metrics,
         "attribution":ATTR}
    out.mkdir(parents=True,exist_ok=True)
    for n,b in [("weights",package),("evaluation",receipt),("example",example),("example-result",{"conversion_score":round(probability(package,example),8)})]:
        (out/(n+".json")).write_text(json.dumps(b,sort_keys=True,separators=(",",":"))+"\n")
    return receipt


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();print(json.dumps(train(a.archive,a.output),indent=2))
