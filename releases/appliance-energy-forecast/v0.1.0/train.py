"""Reproduce StackWeft Appliance Energy Forecast from pinned UCI source bytes."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from inference import ATTR, FEATURES, estimate, features, validate

URL = "https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip"
SOURCE_SHA = "2fccf354445d886e7917620b0195db1f3e3e34d5a067a93b844694a4c561255a"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    with path.open("rb") as stream:
        raw = stream.read(12_000_001)
    if sha(raw) != SOURCE_SHA:
        raise ValueError("UCI archive SHA-256 mismatch")
    with ZipFile(io.BytesIO(raw)) as z:
        f = z.read("energydata_complete.csv")
    hist, result = [], {"train": [], "validation": [], "test": []}
    for row in csv.DictReader(io.StringIO(f.decode())):
        dt = datetime.strptime(row["date"], "%Y-%m-%d %H:%M:%S")
        val = int(row["Appliances"])
        if hist and dt - hist[-1][0] != timedelta(minutes=10):
            hist = []
        if len(hist) == 4:
            partition = "train" if dt < datetime(2016,4,1) else "validation" if dt < datetime(2016,5,1) else "test"
            observed = {"observed_at": hist[-1][0].strftime("%Y-%m-%d %H:%M:%S"),
                        "recent_wh": [x[1] for x in hist]}
            result[partition].append((dt.isoformat(), observed, val))
            hist.pop(0)
        hist.append((dt,val))
    if not all(result.values()):
        raise ValueError("empty partition")
    return result, sha(f)


def record(path,data):
    path.write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")


def pack(model, units=100):
    trees=[]
    for est in model.estimators_.flat:
        t=est.tree_
        trees.append([[round(float(t.value[i,0,0])*model.learning_rate*units)]
                      if t.children_left[i] < 0 else [int(t.feature[i]),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])]
                      for i in range(t.node_count)])
    return validate({"format":"stackweft.energy.forest.v1","features":FEATURES,"base_centiwh":round(float(model.init_.constant_.item())*units),"trees":trees})


def metrics(y,pred):
    delta=np.asarray(pred,dtype=float)-y
    return {"records":len(y),"mae_wh":round(float(np.mean(abs(delta))),8),
            "rmse_wh":round(float(np.sqrt(np.mean(delta**2))),8),
            "peak_records":int(sum(y>=250)),
            "peak_mae_wh":round(float(np.mean(abs(delta[y>=250]))),8) if np.any(y>=250) else None}


def run(path, out):
    split, csv_sha = load(path)
    X={k:np.asarray([features(x[1]) for x in rows],dtype=np.float32) for k,rows in split.items()}
    Y={k:np.asarray([x[2] for x in rows]) for k,rows in split.items()}
    history=[]
    best=None
    for depth,count in [(1,12),(2,24),(3,24),(3,48)]:
        m=GradientBoostingRegressor(n_estimators=count,max_depth=depth,loss="absolute_error",
            learning_rate=0.15,min_samples_leaf=16,random_state=46)
        m.fit(X["train"],Y["train"])
        mval=metrics(Y["validation"],m.predict(X["validation"]))
        history.append({"depth":depth,"trees":count,"float_validation":mval})
        key=(mval["mae_wh"],count,depth)
        if best is None or key<best[0]:
            best=(key,m)
    _,m=best; compact=pack(m)
    out.mkdir(parents=True,exist_ok=True)
    results={}; partitions={}
    for k, rows in split.items():
        partitions[k]={"records":len(rows),"first_target":rows[0][0],"last_target":rows[-1][0],
                       "sha256":sha(json.dumps(rows,sort_keys=True,separators=(",",":")).encode())}
        if k=="train": continue
        float_predictions=m.predict(X[k])
        packed=[estimate(compact,v) for v in X[k]]
        results[k]={"persistence":metrics(Y[k],X[k][:,3]),
                    "recent_four_median":metrics(Y[k],np.median(X[k][:,:4],axis=1)),
                    "float":metrics(Y[k],float_predictions),"compact":metrics(Y[k],packed),
                    "max_compact_deviation_wh":round(float(np.max(abs(np.maximum(0,float_predictions)-packed))),8)}
        # Worst-case additive rounding bound across base and leaves.
        if results[k]["max_compact_deviation_wh"] > .0051*(1+len(compact["trees"])):
            raise ValueError("packed forest disagrees with training predictions")
    evidence={"source":{"doi":"10.24432/C5VC8G","url":URL,"archive_sha256":SOURCE_SHA,"csv_sha256":csv_sha,"license":"CC BY 4.0"},
              "method":"Chronological target dates: before April train, April validation, May test. Validation MAE selects depth and number of trees. No future readings.",
              "partitions":partitions,"candidate_trials":history,"results":results,
              "leaf_value_storage":{"binary64_bytes_per_leaf":8,"compact_int32_bytes_per_leaf":4,"rounding_unit_wh":0.01,
                                    "float_leaf_bytes":8*sum(len(n)==1 for t in compact["trees"] for n in t),
                                    "integer_leaf_bytes":4*sum(len(n)==1 for t in compact["trees"] for n in t),
                                    "json_is_transport_not_binary":True},
              "model":{"depth":m.max_depth,"trees":len(compact["trees"])},"attribution":ATTR}
    example=split["test"][0][1]
    for name,data in {"weights":compact,"evaluation":evidence,"example":example,
                      "example-result":{"forecast_wh":estimate(compact,features(example)),"horizon_minutes":10}}.items():
        record(out/(name+".json"),data)
    return evidence


if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("uci_zip",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args(); print(json.dumps(run(a.uci_zip,a.out)["results"],indent=2))
