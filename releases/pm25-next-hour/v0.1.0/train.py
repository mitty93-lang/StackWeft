"""Train from the signed-off UCI download. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

from inference import KEYS, SPEC, features, load_weights, score

DATA_HASH = "b04da438b2f331ac0ffd45aebdfec0d20d2367feb5f6948c4b1f7ce1191e33c4"
DATA_URL = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"
ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"

def sha(x):
    return hashlib.sha256(x).hexdigest()


def put(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=None if path.name=="weights.json" else 2, allow_nan=False)+"\n", encoding="utf-8")


def dataset(path):
    if path.stat().st_size > 10_000_000:
        raise ValueError("Unexpected UCI ZIP size")
    raw = path.read_bytes()
    if sha(raw) != DATA_HASH:
        raise ValueError("UCI archive checksum mismatch")
    rows = []
    with ZipFile(io.BytesIO(raw)) as outer:
        inner = outer.read("PRSA2017_Data_20130301-20170228.zip")
    with ZipFile(io.BytesIO(inner)) as z:
        names = sorted(n for n in z.namelist() if n.endswith(".csv"))
        if len(names) != 12:
            raise ValueError("Expected 12 station files")
        for n in names:
            d = pd.read_csv(io.BytesIO(z.read(n)))
            t = pd.to_datetime(d[["year", "month", "day", "hour"]])
            if not (t.diff().iloc[1:] == pd.Timedelta(hours=1)).all() or d["station"].nunique() != 1:
                raise ValueError("Non-contiguous readings or mixed station")
            pm = d["PM2.5"]
            row = pd.DataFrame(dict(time=t, station=d.station, pm_now=pm,
                pm_1h_ago=pm.shift(1), pm_2h_ago=pm.shift(2), pm_3h_ago=pm.shift(3),
                pm_6h_ago=pm.shift(6), pm_24h_ago=pm.shift(24), temperature=d.TEMP,
                pressure=d.PRES, dew_point=d.DEWP, rain=d.RAIN, wind_speed=d.WSPM,
                hour=d.hour, target=pm.shift(-1)))
            row["target_time"] = t.shift(-1)
            rows.append(row.dropna(subset=["pm_now","target"]))
    market = pd.concat(rows,ignore_index=True)
    v,t = pd.Timestamp("2015-09-01"),pd.Timestamp("2016-03-01")
    return (market[market.target_time < v], market[(market.time>=v)&(market.target_time<t)],
            market[market.time>=t])


def x(d):
    m = d[list(KEYS)].to_numpy(dtype=np.float64)
    return np.c_[m, m[:,0,None]-m[:,1:6]]


def stats(d,y):
    actual = d.target.to_numpy()
    return {"mae":round(float(mean_absolute_error(actual,y)),8),
            "rmse":round(float(root_mean_squared_error(actual,y)),8)}


def export(m):
    trees = []
    for (predictor,) in m._predictors:
        ts = []
        for n in predictor.nodes:
            if n["is_leaf"]:
                ts.append([float(n["value"])])
            else:
                ts.append([int(n["feature_idx"]),float(n["num_threshold"]) if np.isfinite(n["num_threshold"]) else None,
                    bool(n["missing_go_to_left"]),int(n["left"]),int(n["right"])])
        trees.append(ts)
    return {"schema":SPEC,"keys":list(KEYS),"base":float(m._baseline_prediction.item()),
            "trees":trees,"attribution":ATTR}


def train(path, dest):
    a,b,c = dataset(path)
    report = {"source_zip_sha256":DATA_HASH,"source_url":DATA_URL,
              "time_zone":"Asia/Shanghai","stations":int(c.station.nunique()),"counts":
              {"train":len(a),"validation":len(b),"test":len(c)},"validation":[]}
    candidates = [(15,80),(23,120),(31,150)]
    for leaves,n in candidates:
        m = HistGradientBoostingRegressor(loss="absolute_error",max_iter=n,max_leaf_nodes=leaves,
            learning_rate=.1,min_samples_leaf=64,l2_regularization=1,early_stopping=False,random_state=2026)
        m.fit(x(a),a.target)
        report["validation"].append({"leaves":leaves,"iterations":n,**stats(b,np.maximum(0,m.predict(x(b))))})
    best=min(report["validation"],key=lambda r:(r["mae"], r["iterations"]))
    m = HistGradientBoostingRegressor(loss="absolute_error",max_iter=best["iterations"],max_leaf_nodes=best["leaves"],
        learning_rate=.1,min_samples_leaf=64,l2_regularization=1,early_stopping=False,random_state=2026)
    ab=pd.concat([a,b]); m.fit(x(ab),ab.target)
    predicted=np.maximum(0,m.predict(x(c)))
    report["test"]={"model":stats(c,predicted),"persistence":stats(c,c.pm_now),
                    "sha256":sha(c[["time","station",*KEYS,"target"]].to_csv(index=False).encode()),
                    "stations":{}}
    for station in sorted(c.station.unique()):
        mask=(c.station==station).to_numpy()
        report["test"]["stations"][station]={"records":int(mask.sum()), "model":stats(c[mask],predicted[mask]),
                                               "persistence":stats(c[mask],c[mask].pm_now)}
    dest.mkdir(parents=True,exist_ok=True)
    put(dest/"weights.json",export(m))
    w=load_weights(dest/"weights.json")
    frame=c.iloc[np.linspace(0,len(c)-1,120,dtype=int)]
    batch=[]
    for ii,r in enumerate(frame.itertuples(index=False,name=None)):
        series=dict(zip(frame.columns,r))
        row={k:None if pd.isna(series[k]) else float(series[k]) for k in KEYS}
        forecast=score(w,row)
        batch.append({"input":row,"observed_next_hour":float(series["target"]),
                      "station":series["station"],"local_time":str(series["time"]),"result":forecast})
    idx=np.linspace(0,len(c)-1,120,dtype=int)
    if np.max(np.abs(np.asarray([r["result"]["pm25_next_hour_ug_m3"] for r in batch])-predicted[idx]))>1e-7:
        raise ValueError("Exported tree decisions differ from original model")
    put(dest/"holdout-examples.json",batch)
    put(dest/"example.json",batch[0]["input"])
    put(dest/"example-result.json",batch[0]["result"])
    put(dest/"evaluation.json",report)
    print(json.dumps({k:v for k,v in report["test"].items() if k!="stations"},sort_keys=True))

if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("uci_zip",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();train(a.uci_zip,a.output)
