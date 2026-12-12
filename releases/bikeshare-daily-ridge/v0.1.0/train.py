# MIT | Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Train ridge models and select hyperparameters using the chronological validation split."""
import hashlib
import math
import platform
import sys
from pathlib import Path
import numpy as np
from inference import ATTR,NAMES,ORIGIN,encode,features,fingerprint,metrics,predict,read,split


def fit(rows,interactions,alpha):
    x=np.array([features(ds,p,interactions) for ds,p,_ in rows])
    y=np.array([y/10000 for _,_,y in rows])
    pen=np.eye(x.shape[1])*alpha
    pen[0,0]=0
    w=np.linalg.solve(x.T@x+pen,x.T@y).tolist()
    fn=lambda ds,p:max(0.0,10000*math.fsum(a*b for a,b in zip(w,features(ds,p,interactions))))
    return w,fn


def run(path,initial=False):
    rows=read(path/"daily.csv");parts=split(rows)
    tr,v,te=(parts[k] for k in ("train","validation","test"))
    assert tr[-1][0]<v[0][0] and v[-1][0]<te[0][0]
    simple={"previous_day":lambda t,p:p[-1],"previous_week":lambda t,p:p[0]}
    baselines={k:metrics(v,f) for k,f in simple.items()}
    base=min(simple,key=lambda k:baselines[k]["mae"])
    if initial:
        print(encode({"baseline_validation":baselines,"chosen":base,"records":{k:len(w) for k,w in parts.items()}}))
        return
    trial=[]
    for inter in (False,True):
        for a in (.0001,.001,.01,.1,1.):
            w,fn=fit(tr,inter,a)
            trial.append((metrics(v,fn)["mae"],inter,a,w,fn))
    val,inter,a,w,fn=min(trial,key=lambda x:x[:3])
    step=max(map(abs,w))/32767
    m={"schema":"stackweft.bikeshare-daily-ridge.v1","attribution":ATTR,
       "features":list(NAMES[:len(w)]),"origin":ORIGIN.isoformat(),"interactions":inter,
       "coefficient_step":step,"coefficients":[round(v/step) for v in w]}
    q=lambda t,p:predict(m,t,p)
    qv=metrics(v,q)["mae"]
    if not (qv<baselines[base]["mae"] and abs(qv-val)<2):
        raise ValueError("validation failed promotion gate")
    receipt={"attribution":ATTR,"data_sha256":hashlib.sha256((path/"daily.csv").read_bytes()).hexdigest(),
      "original_days":len(rows),"lag_history_days":7,"baseline_selection":base,"baseline_validation_candidates":baselines,
      "baseline":{k:metrics(b,simple[base]) for k,b in parts.items()},
      "model":{k:metrics(b,q) for k,b in parts.items()},
      "splits":{k:{"start":b[0][0],"end":b[-1][0],"sha256":fingerprint(b),"records":len(b)} for k,b in parts.items()},
      "optimization":{"float64_validation_mae":val,"int16_bytes":2*len(w),"float64_bytes":8*len(w),
      "max_validation_prediction_change":round(max(abs(q(t,p)-fn(t,p)) for t,p,_ in v),6)},
      "selection":{"interactions":inter,"ridge_alpha":a,"validation_trials":[[i,a,s] for s,i,a,*_ in trial]},
      "environment":{"python":platform.python_version(),"numpy":np.__version__,"arch":platform.machine(),"compute":"CPU"}}
    t,p,_=te[0]
    for name,obj in (("weights",m),("evaluation",receipt),("example",{"date":t,"previous_seven_rentals":p})):
        (path/(name+".json")).write_text(encode(obj)+"\n",encoding="utf-8")
    print(encode(receipt))


if __name__=="__main__":
    run(Path(sys.argv[1]),len(sys.argv)>2 and sys.argv[2]=="baseline")
