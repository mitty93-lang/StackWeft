"""Train StoryGauge from the pinned real UCI Online News Popularity archive."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score, brier_score_loss
from inference import ATTR,COLS,validate,score

CSV_SHA="b66d9088632308cc27fa35af847650d174a5a50503987c4e511de94a99d1c218"
MEMBER="OnlineNewsPopularity/OnlineNewsPopularity.csv"
SOURCE="https://archive.ics.uci.edu/static/public/332/online+news+popularity.zip"
THRESHOLD=1400


def canonical(x):
    return (json.dumps(x,sort_keys=True,separators=(",",":"))+"\n").encode()


def sha(b):return hashlib.sha256(b).hexdigest()


def rows(zippath):
    with ZipFile(zippath) as z:
        if z.getinfo(MEMBER).file_size>25_000_000:
            raise ValueError("Unexpected CSV size.")
        raw=z.read(MEMBER)
    if sha(raw)!=CSV_SHA:
        raise ValueError("Upstream CSV checksum differs.")
    reader=csv.reader(io.StringIO(raw.decode("ascii")))
    columns=[k.strip() for k in next(reader)]
    rules=[columns.index(k) for k in (*COLS,"timedelta","shares")]
    result=[]
    for row in reader:
        r=tuple(float(row[i]) for i in rules)
        if any(not np.isfinite(v) or v<0 for v in r):
            raise ValueError("Unexpected source measurement.")
        result.append((r[-2],r[:-2],int(r[-1]>=THRESHOLD)))
    result.sort(key=lambda row: -row[0])
    # Days kept intact at boundaries; repeated input vectors removed from later splits.
    times=sorted({x[0] for x in result},reverse=True)
    cuts=(times[int(len(times)*.64)],times[int(len(times)*.80)])
    split=[[],[],[]]
    seen=set()
    for day,x,y in result:
        if x in seen:continue
        seen.add(x)
        which=0 if day>cuts[0] else 1 if day>cuts[1] else 2
        split[which].append((day,x,y))
    return split, cuts


def metric(y,p):
    return dict(ap=round(float(average_precision_score(y,p)),8),
                auc=round(float(roc_auc_score(y,p)),8),
                brier=round(float(brier_score_loss(y,p)),8))


def fit(archive,out):
    split,days=rows(archive)
    xs=[np.array([r[1] for r in d]) for d in split]
    ys=[np.array([r[2] for r in d]) for d in split]
    logged=np.log1p(xs[0]); means=logged.mean(axis=0);scales=logged.std(axis=0)
    scales=np.maximum(scales,1e-5)
    def limits(n):
        return [sorted({float(q) for q in np.quantile(x,np.linspace(0,1,n+2)[1:-1],method="nearest") if q>0}) if n else [] for x in xs[0].T]
    def prep(data,cuts):
        z=(np.log1p(data)-means)/scales
        extra=[data[:,i]>=b for i,g in enumerate(cuts) for b in g]
        return np.column_stack((z,*extra)) if extra else z
    baseline=LogisticRegression(C=.1,max_iter=400).fit(prep(xs[0],limits(0)),ys[0])
    baseline_scores=[baseline.predict_proba(prep(x,limits(0)))[:,1] for x in xs]
    runs=[]
    for n,k in [(4,.03),(8,.03),(12,.03),(8,.2)]:
        cuts=limits(n)
        lr=LogisticRegression(C=k,max_iter=400).fit(prep(xs[0],cuts),ys[0])
        z={"schema":"stackweft.storygauge.v1","attribution":ATTR,"columns":list(COLS),
           "means":list(map(float,means)),"scales":list(map(float,scales)),"cuts":cuts,
           "scale":100_000,"weights":[int(round(100_000*t)) for t in [lr.intercept_[0],*lr.coef_[0]]]}
        v=validate(z)
        val=[score(v,dict(zip(COLS,map(float,x))))["historical_share_score"] for x in xs[1]]
        runs.append((metric(ys[1],val),n,k,z))
    selected=max(runs,key=lambda r:(r[0]["ap"],-len(r[3]["weights"])))
    m=selected[3]
    ranked=[[score(m,dict(zip(COLS,map(float,row))))["historical_share_score"] for row in x] for x in xs]
    reports={k:{"rows":len(d),"positives":int(y.sum()),"sha256":sha(canonical(d)),
                "model":metric(y,s),"linear_baseline":metric(y,b),
                "constant_baseline":metric(y,np.full(len(y),ys[0].mean()))}
             for k,d,y,s,b in zip(("train","validation","test"),split,ys,ranked,baseline_scores)}
    ev={"attribution":ATTR,"csv_sha256":CSV_SHA,"source":SOURCE,"threshold":THRESHOLD,
        "time_cutoffs_days":days,"metrics":reports,"validation_grid":[{"cuts":n,"C":c,**r} for r,n,c,_ in runs],
        "selected":{"cuts":selected[1],"C":selected[2],"parameters":len(m["weights"])},
        "versions":{"numpy":np.__version__,"scikit-learn":sklearn.__version__}}
    out.mkdir(parents=True)
    example=dict(zip(COLS,map(float,xs[2][0])))
    for name,value in (("weights",m),("evaluation",ev),("example",example),("example-result",score(m,example))):
        (out/(name+".json")).write_bytes(canonical(value))
    return ev


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    print(json.dumps(fit(a.archive,a.output),indent=2))
