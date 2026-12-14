"""Validate the pinned Avila dataset and classify official normalized feature rows."""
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

SHA="6a7e552eb45f8766a4207a6407fcff98d25ac5482759f2ca84a871dd9f5ca202"
LABELS="ABCDEFGH I WXY".replace(" ","")


def parse(fields):
    if len(fields)!=10:
        raise ValueError("expected 10 Avila normalized features")
    x=tuple(float(v) for v in fields)
    if not all(math.isfinite(v) for v in x):
        raise ValueError("nonfinite feature")
    return x


def dataset(path):
    with path.open("rb") as f:
        raw=f.read(3_000_001)
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("unexpected source archive SHA-256")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        parts=[]
        for split,n in (("tr",10430),("ts",10437)):
            block=z.read(f"avila/avila-{split}.txt")
            rows=list(csv.reader(io.StringIO(block.decode("ascii"))))
            if len(rows)!=n or any(len(r)!=11 or r[-1] not in set(LABELS) for r in rows):
                raise ValueError("invalid source rows")
            parts.append([(parse(r[:10]),r[-1]) for r in rows])
    return parts


def predict(m, x):
    node=0
    for _ in range(len(m["feature"])):
        j=m["feature"][node]
        if j < 0:
            return m["labels"][m["winner"][node]]
        node=(m["left"] if x[j]<=m["threshold"][node] else m["right"])[node]
    raise ValueError("invalid tree traversal")


def training(data, out):
    from sklearn.tree import DecisionTreeClassifier
    import sklearn
    import numpy
    tr,ts=dataset(data)
    train_features={r for r,_ in tr}
    orig=len(ts)
    ts=[(x,l) for x,l in ts if x not in train_features]
    x,y=zip(*tr)
    c=DecisionTreeClassifier(max_depth=9,min_samples_leaf=8,random_state=17).fit(x,y)
    t=c.tree_
    m=dict(schema=1,labels=c.classes_.tolist(), feature=t.feature.tolist(), threshold=t.threshold.tolist(),
           left=t.children_left.tolist(),right=t.children_right.tolist(),winner=t.value[:,0,:].argmax(1).tolist())
    xh,yh=zip(*ts)
    expected=c.predict(xh).tolist()
    # sklearn trees receive float32; the user CLI explicitly canonicalizes to the same precision.
    pred=[predict(m,float32(x)) for x in xh]
    assert pred==expected
    majority=Counter(y).most_common(1)[0][0]
    stats={l:{"rows":yh.count(l),"correct":sum(a==b==l for a,b in zip(yh,pred))} for l in m["labels"]}
    ev=dict(source_sha256=SHA,training_rows=len(tr),holdout=dict(rows=len(ts),correct=sum(a==b for a,b in zip(yh,pred)),
        majority_correct=yh.count(majority),exact_training_overlap_rows_removed=orig-len(ts),per_label=stats),
        python_packages={"numpy":numpy.__version__,"scikit-learn":sklearn.__version__})
    out.mkdir(exist_ok=True)
    for name,v in (("weights",m),("evaluation",ev)):
        (out/f"{name}.json").write_text(json.dumps(v,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    (out/"example.csv").write_text(",".join(str(x) for x in ts[0][0])+"\n")
    print(json.dumps(ev,indent=2))


def float32(row):
    import struct
    return struct.unpack("10f",struct.pack("10f",*row))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="op",required=True)
    for op in ("inspect","train","predict"):
        s=sub.add_parser(op)
        s.add_argument("path",type=Path)
        if op=="train": s.add_argument("out",type=Path)
        if op=="predict": s.add_argument("features",type=Path)
    a=p.parse_args()
    try:
        if a.op=="inspect":
            tr,ts=dataset(a.path)
            print(json.dumps({"train":len(tr),"test":len(ts),"archive_sha256":SHA,"license":"CC BY 4.0"}))
        elif a.op=="train":
            training(a.path,a.out)
        else:
            m=json.loads(a.path.read_text())
            with a.features.open(newline="") as f:
                for i,row in enumerate(csv.reader(f),1):
                    if i>10000: raise ValueError("row limit exceeded")
                    print(json.dumps({"row":i,"label":predict(m,float32(parse(row))) }))
    except (ValueError,OSError,KeyError,OverflowError,zipfile.BadZipFile) as exc:
        p.exit(2,f"FolioMeasure rejected input: {exc}\n")
