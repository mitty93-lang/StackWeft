# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Prepare official UCI data, freeze chronological splits and train ridge models."""
import argparse
import base64
import hashlib
import json
import math
import platform
from pathlib import Path
import struct
import numpy as np
from inference import CREDIT, DATA_SHA256, FEATURES, SCHEMA, vector, load, predict

SOURCE = "https://archive.ics.uci.edu/static/public/9/auto+mpg.zip"
ROOT = Path(__file__).resolve().parent


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canon(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode()


def dump(path,obj):
    path.write_bytes((json.dumps(obj,indent=2,ensure_ascii=True)+"\n").encode())


def split(path):
    raw=path.read_bytes()
    if digest(raw)!=DATA_SHA256:
        raise ValueError("dataset SHA-256 does not match official source snapshot")
    parts={k:[] for k in ("train","validation","test")}
    dropped=0
    unique=set()
    for line in raw.decode("ascii").splitlines():
        columns=line.split(maxsplit=8)
        if len(columns)!=9:
            raise ValueError("invalid data row")
        if "?" in columns[:8]:
            dropped+=1
            continue
        y,*x=map(float,columns[:8])
        key=tuple(x)
        if key in unique:
            dropped+=1
            continue
        unique.add(key)
        year=x[5]
        parts["train" if year<=78 else "validation" if year<=80 else "test"].append([x,y])
    return parts,dropped


def model_matrix(rows, means,scales,degree):
    return np.array([vector(x,means,scales,degree) for x,_ in rows])


def outcome(y,p):
    errors=[abs(float(a)-float(b)) for a,b in zip(y,p)]
    return {"records":len(errors),"mae_mpg":round(math.fsum(errors)/len(errors),6),
            "rmse_mpg":round(math.sqrt(math.fsum(x*x for x in errors)/len(errors)),6)}


def fit(rows,means,scales,degree,alpha):
    M=model_matrix(rows,means,scales,degree)
    R=np.eye(M.shape[1])*alpha
    R[0,0]=0
    y=np.array([row[1] for row in rows])
    return np.linalg.solve(M.T@M+R,M.T@y)


def runner(raw,out,baseline_only=False):
    splits,drop=split(raw)
    train,valid,test=(splits[k] for k in ("train","validation","test"))
    X=np.array([x[:6] for x,y in train])
    means=X.mean(axis=0).tolist()
    scales=X.std(axis=0).tolist()
    yv=[r[1] for r in valid]
    trials=[]
    for degree,alpha in ([(1,1.0)] if baseline_only else [(1,1.0),(2,1.0),(2,4.0),(2,16.0)]):
        coef=fit(train,means,scales,degree,alpha)
        metrics=outcome(yv,model_matrix(valid,means,scales,degree)@coef)
        trials.append((degree,alpha,coef,metrics))
    if baseline_only:
        print(json.dumps(trials[0][3]))
        return
    degree,alpha,coef,metrics=min(trials,key=lambda r:r[3]["mae_mpg"])
    vt=model_matrix(valid,means,scales,degree) @ coef
    binary=struct.pack("<"+"f"*len(coef),*coef)
    weight={"schema":SCHEMA,"attribution":CREDIT,"license":"MIT","dataset":"https://doi.org/10.24432/C5859H",
            "degree":degree,"ridge_alpha":alpha,"features":list(FEATURES),"means":means,"scales":scales,
            "encoding":"float32-le/base64","coefficients":base64.b64encode(binary).decode()}
    out.mkdir(parents=True,exist_ok=True)
    paths={}
    for key,rows in splits.items():
        content=canon(rows)
        (out/(key+".json")).write_bytes(content)
        paths[key]={"sha256":digest(content),"records":len(rows)}
    dump(out/"weights.json",weight)
    portable=load(out/"weights.json")
    predictions=[predict(portable,x) for x,_ in valid]
    diff=max(abs(p-q) for p,q in zip(predictions,vt))
    if diff>=0.0001:
        raise ValueError("float32 replay changed validation predictions by too much")
    scores={key:outcome([y for x,y in rows],[predict(portable,x) for x,y in rows]) for key,rows in splits.items()}
    case={"attribution":CREDIT,"dataset_source":SOURCE,"dataset_sha256":DATA_SHA256,"dataset_license":"CC BY 4.0",
          "selection":"Minimum validation MAE, no holdout used for model selection",
          "environment":{"python":platform.python_version(),"numpy":np.__version__,"platform":platform.system(),
                         "machine":platform.machine(),"compute":"CPU, single BLAS thread in release run"},
          "split_membership":"1970–1978 train, 1979–1980 validation, 1981–1982 holdout",
          "dropped_missing_or_duplicate":drop,"source_rows":sum(len(p) for p in splits.values())+drop,
          "splits":paths,"scores":scores,"trials":[{"degree":d,"alpha":a,"validation":m} for d,a,c,m in trials],
          "linear_test_baseline":outcome([r[1] for r in test],model_matrix(test,means,scales,1)@trials[0][2]),
          "coefficient_bytes":{"float64":len(coef)*8,"float32":len(binary)},
          "max_validation_prediction_delta_mpg":float(diff),
          "weights_sha256":digest((out/"weights.json").read_bytes())}
    dump(out/"evaluation.json",case)
    dump(out/"example.json",test[0][0])
    print(json.dumps(case,indent=2,ensure_ascii=False))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("raw",type=Path)
    p.add_argument("--out",type=Path,default=ROOT/"verified-run")
    p.add_argument("--baseline-only",action="store_true")
    a=p.parse_args()
    runner(a.raw,a.out,a.baseline_only)
