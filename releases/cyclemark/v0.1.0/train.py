"""Train CycleMark from the pinned UCI archive and save four reproduction records."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean,median
from zipfile import ZipFile
import numpy as np
from inference import KEYS,predict,validate

ZIP_SHA="5043f19d06e6dbfd4b9640596c92eb26d6fdecabeefab98437fb07a27d748b70"
DATA_SHA="c95f0e52fb8381a14a24aa7e9f4b50f72a08639ecfd8cc619ab779919dbd448b"
SEED="cyclemark-vendor-split-v1"
ALPHAS=(0.01,0.1,1.,10.,100.)

def records(path):
    with ZipFile(path) as z:
        raw=z.read("machine.data")
    if hashlib.sha256(raw).hexdigest()!=DATA_SHA:
        raise ValueError("unexpected dataset member digest")
    groups=[]
    for row in csv.reader(io.StringIO(raw.decode("ascii"))):
        if len(row)!=10:
            raise ValueError("unexpected UCI row width")
        # Cols 0/1 are vendor/model, 8 is published relative performance;
        # ERP, the estimated performance in col 9, is excluded as a predictor.
        groups.append((row[0],row[1],[int(v) for v in row[2:8]],int(row[8])))
    if len(groups)!=209:
        raise ValueError("expected 209 source rows")
    return groups

def partition(rows):
    names=sorted({r[0] for r in rows},key=lambda v:hashlib.sha256((SEED+":"+v).encode()).digest())
    assert len(names)==30
    groups=[set(names[:18]),set(names[18:24]),set(names[24:])]
    sets=[[r for r in rows if r[0] in g] for g in groups]
    return groups,sets

def learn(rows,alpha):
    raw=np.array([r[2] for r in rows],dtype=float)
    x=np.log1p(raw)
    mu=x.mean(axis=0)
    std=x.std(axis=0)
    std=np.where(std>0,std,1)
    xx=(x-mu)/std
    y=np.log1p(np.array([r[3] for r in rows],dtype=float))
    intercept=y.mean()
    coef=np.linalg.solve(xx.T@xx+alpha*np.eye(len(KEYS)),xx.T@(y-intercept))
    row=lambda a:[round(float(v),12) for v in a]
    return validate({"schema":"stackweft.cyclemark.logridge.v1","attribution":"Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC","features":list(KEYS),
          "intercept":round(float(intercept),12),"means":row(mu),"scales":row(std),
          "coefficients":row(coef),"training_bounds":list(map(list,zip(row(raw.min(axis=0)),row(raw.max(axis=0))))),"alpha":alpha})

def score(weights,rows):
    errs=[abs(predict(weights,dict(zip(KEYS,r[2])))["estimated_prp"]-r[3]) for r in rows]
    return {"mae":round(mean(errs),9),"rmse":round(math.sqrt(mean([e*e for e in errs])),9)}

def write(path,body):
    path.write_text(json.dumps(body,sort_keys=True,indent=2)+"\n",encoding="utf-8")

def prepare(path,out):
    if hashlib.sha256(path.read_bytes()).hexdigest()!=ZIP_SHA:
        raise ValueError("input archive does not match pinned UCI SHA-256")
    groups,(fit,val,test)=partition(records(path))
    grid=[{"alpha":a,"validation":score(learn(fit,a),val)} for a in ALPHAS]
    selected=min(grid,key=lambda x:(x["validation"]["mae"],x["alpha"]))["alpha"]
    w=learn(fit+val,selected)
    baseline=median([r[3] for r in fit+val])
    errors=[abs(r[3]-baseline) for r in test]
    ex=dict(zip(KEYS,test[0][2]))
    out.mkdir(parents=True,exist_ok=True)
    write(out/"weights.json",w)
    write(out/"evaluation.json",{"source_zip_sha256":ZIP_SHA,"source_member_sha256":DATA_SHA,
       "grouping":"vendor, disjoint hash-ranked assignment fixed before training",
       "groups":[sorted(g) for g in groups],"rows":[len(fit),len(val),len(test)],
       "validation_grid":grid,"selected_alpha":selected,"holdout":score(w,test),
       "train_validation_median_baseline":{"prediction":baseline,"mae":round(mean(errors),9),
       "rmse":round(math.sqrt(mean([e*e for e in errors])),9)},"source_rows":209,"feature_count":6})
    write(out/"example.json",ex)
    write(out/"example-result.json",predict(w,ex))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("archive",type=Path)
    a.add_argument("--out",type=Path,default=Path("verified-run"))
    x=a.parse_args()
    prepare(x.archive,x.out)
if __name__=="__main__":main()
