"""Classify recorded ASTER forest features and gate historical benchmark evidence."""
# SPDX-License-Identifier: MIT
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

SHA="5859642d8f5b5ad6e423a898eff252171fb9d8559db9a647ea5a203da8537280"
FAMILIES=("b","pred_minus_obs_H_b","pred_minus_obs_S_b")
ATTR=["class"]+[f"{a}{i}" for a in FAMILIES for i in range(1,10)]


def parse(fields):
    if len(fields)!=27: raise ValueError("27 recorded numeric features required")
    x=tuple(float(v) for v in fields)
    if not all(math.isfinite(v) for v in x): raise ValueError("nonfinite feature")
    return x


def data(path):
    with path.open("rb") as f: raw=f.read(150_001)
    if hashlib.sha256(raw).hexdigest()!=SHA: raise ValueError("dataset digest differs")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        parts=[]
        for name,n in (("training.csv",198),("testing.csv",325)):
            reader=csv.reader(io.StringIO(z.read(name).decode("ascii")))
            if next(reader)!=ATTR: raise ValueError("unexpected mapping feature names")
            rows=[(parse(r[1:]),r[0].strip()) for r in reader]
            if len(rows)!=n or {y for _,y in rows}!={"d","h","s","o"}:
                raise ValueError("unexpected labels or row count")
            parts.append(rows)
    return parts


def classify(m,row):
    x=parse(row)
    scores=[sum(a*b for a,b in zip(coef,x,strict=True))+bias
            for coef,bias in zip(m["coefficients"],m["intercepts"],strict=True)]
    return m["labels"][max(range(len(scores)),key=scores.__getitem__)]


def gate(metrics,min_recall,min_rows):
    if type(min_rows) is not int or min_rows<1 or not math.isfinite(min_recall) or not 0<=min_recall<=1:
        raise ValueError("invalid coverage threshold")
    rows=metrics["holdout"]["classes"]
    if set(rows)!={"d","h","o","s"}: raise ValueError("incomplete class evidence")
    blocked=[]
    for name, c in sorted(rows.items()):
        n,k=c["rows"],c["correct"]
        if type(n) is not int or type(k) is not int or not 0<=k<=n:
            raise ValueError("invalid confusion counts")
        if n<min_rows or k<min_recall*n: blocked.append(name)
    return {"pass":not blocked,"blocked_classes":blocked,"min_recall":min_recall,"min_rows":min_rows,"scope":"historical_benchmark_only"}


def train(path,out):
    from sklearn.discriminant_analysis import LinearDiscriminantAnalysis
    import sklearn
    tr,te=data(path)
    candidates={x for x,_ in tr}
    te=[(x,y) for x,y in te if x not in candidates]
    x,y=zip(*tr)
    f=LinearDiscriminantAnalysis(solver="lsqr",shrinkage="auto").fit(x,y)
    m={"labels":f.classes_.tolist(),"coefficients":f.coef_.tolist(),"intercepts":f.intercept_.tolist()}
    xs, labels=zip(*te)
    predictions=[classify(m,x) for x in xs]
    assert predictions==f.predict(xs).tolist()
    baseline=Counter(y).most_common(1)[0][0]
    e={"data_sha256":SHA,"train":len(tr),"holdout":{"rows":len(te),"correct":sum(a==b for a,b in zip(labels,predictions)),
        "majority_correct":labels.count(baseline),"removed_exact_feature_overlaps":325-len(te),
        "classes":{c:{"rows":labels.count(c),"correct":sum(a==b==c for a,b in zip(labels,predictions))} for c in m["labels"]}},
        "scikit_learn":sklearn.__version__}
    out.mkdir(exist_ok=True)
    for k,v in (("weights",m),("evaluation",e),("example",list(te[0][0]))):
        (out/(k+".json")).write_text(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(e,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    for op in ("train","predict","gate"):
        s=sub.add_parser(op);s.add_argument("input",type=Path)
        if op=="train": s.add_argument("out",type=Path)
        if op=="predict":s.add_argument("features",type=Path)
        if op=="gate":
            s.add_argument("--min-recall",type=float,required=True)
            s.add_argument("--min-rows",type=int,required=True)
    a=p.parse_args()
    try:
        if a.op=="train":train(a.input,a.out)
        elif a.op=="predict":print(json.dumps({"label":classify(json.loads(a.input.read_text()),json.loads(a.features.read_text()))}))
        else:
            r=gate(json.loads(a.input.read_text()),a.min_recall,a.min_rows)
            print(json.dumps(r,sort_keys=True));raise SystemExit(not r["pass"])
    except (OSError,ValueError,TypeError,KeyError,zipfile.BadZipFile) as exc:
        p.exit(2,f"CanopyGate rejected input: {exc}\n")
