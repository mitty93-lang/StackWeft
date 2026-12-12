# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Fit by grouped validation; evaluate holdout after final selection."""
import hashlib
import math
import platform
import sys
from pathlib import Path
import numpy as np
from import_data import HEADER
from inference import ATTR,SEED,encode,features,metrics,mixtures,predict,split,split_hash


def fit(rows,degree,log_age,regularization):
    converted=[(*r[:7],math.log1p(r[7]) if log_age else r[7]) for r in rows]
    mu=np.mean(converted,axis=0).tolist()
    sd=np.std(converted,axis=0).tolist()
    x=np.array([features(r[:8],mu,sd,degree,log_age) for r in rows])
    y=np.array([r[-1] for r in rows])
    penalty=np.eye(x.shape[1])*regularization
    penalty[0,0]=0
    coef=np.linalg.solve(x.T@x+penalty,x.T@y).tolist()
    fn=lambda raw:math.fsum(a*b for a,b in zip(coef,features(raw,mu,sd,degree,log_age)))
    return mu,sd,coef,fn


def run(root,stage=None):
    rows,total=mixtures(root/"observations.csv")
    parts=split(rows)
    train,valid,test=(parts[k] for k in ("train","validation","test"))
    groups=lambda r:{q[:7] for q in r}
    assert not (groups(train)&groups(valid) or groups(train)&groups(test) or groups(valid)&groups(test))
    assert sum(map(len,parts.values()))==len(rows)
    base=fit(train,1,False,1.0)[-1]
    initial=metrics(valid,base)
    if stage=="baseline":
        print(encode({"validation_linear":initial,"mix_groups":len(groups(rows)),
                      "rows":{k:len(v) for k,v in parts.items()}}))
        return
    trials=[]
    for degree in (2,3):
        for lam in (0.1,1.0,10.0,100.0):
            mu,sd,coef,fn=fit(train,degree,True,lam)
            trials.append((metrics(valid,fn)["mae_mpa"],degree,lam,mu,sd,coef,fn))
    score,degree,lam,mu,sd,coef,fn=min(trials,key=lambda z:z[:3])
    step=max(map(abs,coef))/32767
    m={"schema":"stackweft.concrete-mix-ridge.v1","attribution":ATTR,"inputs":list(HEADER[:8]),
       "degree":degree,"log_age":True,"mean":mu,"scale":sd,"step":step,
       "coefficients":[round(v/step) for v in coef]}
    quant=lambda x:predict(m,x)
    v=metrics(valid,quant)
    if v["mae_mpa"]>=initial["mae_mpa"] or abs(v["mae_mpa"]-score)>0.01:
        raise ValueError("validation release gate not met")
    report={"attribution":ATTR,"dataset_csv_sha256":hashlib.sha256((root/"observations.csv").read_bytes()).hexdigest(),
      "received_rows":total,"removed_exact_duplicates":total-len(rows),"split_seed":SEED,
      "splits":{k:{"records":len(w),"mix_groups":len(groups(w)),"sha256":split_hash(w)} for k,w in parts.items()},
      "baseline_linear":{k:metrics(w,base) for k,w in parts.items()},
      "float64_validation":metrics(valid,fn),"quantized":{k:metrics(w,quant) for k,w in parts.items()},
      "max_validation_prediction_change_mpa":round(max(abs(quant(r[:8])-fn(r[:8])) for r in valid),6),
      "selection":{"degree":degree,"ridge_lambda":lam,
                   "validation_trials":[[d,l,s] for s,d,l,*_ in trials]},
      "coefficient_encoding":{"int16_bytes":2*len(coef),"float64_bytes":8*len(coef)},
      "environment":{"python":platform.python_version(),"numpy":np.__version__,"arch":platform.machine(),"compute":"CPU"}}
    print(encode(report))
    for name,obj in (("weights",m),("evaluation",report),("example",list(test[0][:8]))):
        (root/(name+".json")).write_text(encode(obj)+"\n",encoding="utf-8")


if __name__=="__main__":
    run(Path(sys.argv[1]),sys.argv[2] if len(sys.argv)>2 else None)
