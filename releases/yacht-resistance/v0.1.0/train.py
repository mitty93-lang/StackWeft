"""Fit a grouped Delft experimental hull holdout. No synthetic data."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from data_split import dataset
from inference import ATTR,KEYS,design,interp,predict,valid


def exact(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()


def score(y,hat):
    return {"mae":round(float(np.abs(y-hat).mean()),8),"rmse":round(float(np.sqrt(np.square(y-hat).mean())),8),"rows":len(y)}


def train(path,out):
    splits=dataset(path)
    tr,va,te=[np.array(rows) for g,rows in splits]
    mean=tr[:,:6].mean(axis=0);scale=np.maximum(tr[:,:6].std(axis=0),1e-6)
    y=np.log1p(tr[:,6])
    by=defaultdict(list)
    for x,v in zip(tr[:,5],y):by[float(x)].append(float(v))
    knots=[[x,sum(v)/len(v)] for x,v in sorted(by.items())]
    residual=y-np.array([interp(knots,x) for x in tr[:,5]])
    results=[]
    for degree in (0,1,2,3):
        A=np.array([design(x,mean,scale,degree) for x in tr[:,:6]])
        for lam in (.1,1.,10.,100.):
            reg=np.eye(A.shape[1])*lam;reg[0,0]=0
            b=np.linalg.solve(A.T@A+reg,A.T@residual)
            m={"schema":"stackweft.hullwake.v1","attribution":ATTR,"features":list(KEYS),"knots":knots,
               "interaction_degree":degree,"coefficients":list(map(float,b)),"mean":list(map(float,mean)),
               "scale":list(map(float,scale)),"min":list(map(float,tr[:,:6].min(axis=0))),"max":list(map(float,tr[:,:6].max(axis=0)))}
            m=valid(m)
            pred=[predict(m,dict(zip(KEYS,map(float,x))))["resistance_ratio"] for x in va[:,:6]]
            results.append((score(va[:,6],pred),degree,lam,m))
    selected=min(results,key=lambda g:(g[0]["mae"],g[1],g[2]));m=selected[3]
    metrics={}
    for name,(groups,rows),data in zip(("train","validation","test"),splits,(tr,va,te)):
        a=np.array([predict(m,dict(zip(KEYS,map(float,x))))["resistance_ratio"] for x in data[:,:6]])
        base=np.array([math.expm1(interp(knots,float(x))) for x in data[:,5]])
        metrics[name]={"groups":len(groups),"rows":len(rows),"model":score(data[:,6],a),
                       "speed_baseline":score(data[:,6],base),"sha256":hashlib.sha256(exact(rows)).hexdigest()}
    report={"attribution":ATTR,"metrics":metrics,
            "split_seed":8537,"grouping":"Exact first five geometric measurements, with all Froude speeds in one partition",
            "selected":{"degree":selected[1],"ridge":selected[2]},
            "validation_grid":[dict(degree=d,ridge=l,**v) for v,d,l,_ in results],"numpy":np.__version__}
    out.mkdir(parents=True)
    example=dict(zip(KEYS,map(float,te[0,:6])))
    for k,v in (("weights",m),("evaluation",report),("example",example),("example-result",predict(m,example))):
        (out/(k+".json")).write_bytes(exact(v))
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("data",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();train(a.data,a.output)
