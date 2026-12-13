"""Deterministic day-split room occupancy evaluation. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
from zipfile import ZipFile
import numpy as np
import sklearn
from sklearn.tree import DecisionTreeClassifier
from inference import CREDIT,SCHEMA,FEATURES,classify,data,validate

ARCH="a0db79ee96ea297c22458ac77a28fba20d41246e75d24b2655ca3ab624cc08fd"
MEMBER="c090ee5c94b61762bfec9d22767864490b51030f98cca030f02822468db25d9c"
URL="https://archive.ics.uci.edu/static/public/864/room+occupancy+estimation.zip"
FOLDS=("train","validation","test")


def sha(x):return hashlib.sha256(x).hexdigest()
def key(x):return ",".join(float(v).hex() for v in x)


def load(path):
    if not path.is_file():raise ValueError("expected pinned archive")
    with path.open("rb") as f:b=f.read(2*1024*1024)
    if sha(b)!=ARCH:raise ValueError("upstream ZIP mismatch")
    with ZipFile(io.BytesIO(b)) as z:r=z.read("Occupancy_Estimation.csv")
    if sha(r)!=MEMBER:raise ValueError("upstream CSV mismatch")
    parts={s:[] for s in FOLDS}; dates={s:set() for s in FOLDS}
    duplicates=Counter(); seen=set(); total=0
    for row in csv.DictReader(io.StringIO(r.decode("utf-8-sig"))):
        day=row["Date"]; name="test" if day.startswith("2018/") else ("train" if day=="2017/12/22" else "validation")
        dates[name].add(day)
        x=tuple(float(np.float32(v)) for v in data([float(row[f]) for f in FEATURES]))
        y=int(row["Room_Occupancy_Count"])>0
        total+=1
        if x in seen:duplicates[name]+=1;continue
        seen.add(x)
        parts[name].append((x,int(y)))
    overlap=[set(x for x,_ in parts[name]) for name in FOLDS]
    if any(a&b for n,a in enumerate(overlap) for b in overlap[n+1:]):raise ValueError("split overlap")
    return parts,dates,dict(raw_rows=total,discarded_exact_feature_repeats=dict(duplicates))


def report(y,p):
    y=list(map(int,y));p=list(map(int,p))
    c=Counter(zip(y,p)); tp=c[1,1];tn=c[0,0];fp=c[0,1];fn=c[1,0]
    return dict(records=len(y),correct=tp+tn,tp=tp,tn=tn,fp=fp,fn=fn,
                f1=round(2*tp/(2*tp+fp+fn),8) if 2*tp+fp+fn else 0,
                balanced_accuracy=round((tp/max(1,tp+fn)+tn/max(1,tn+fp))/2,8))


def xy(rows):return np.array([x for x,y in rows]),np.array([y for x,y in rows])


def model(clf,quantize=False):
    t=clf.tree_; nodes=[]
    for j,f in enumerate(t.feature):
        if f<0:nodes.append([int(clf.classes_[t.value[j][0].argmax()])])
        else:
            cut=float(t.threshold[j])
            if quantize:cut=float(np.float32(cut))
            nodes.append([int(f),cut,int(t.children_left[j]),int(t.children_right[j])])
    return validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,nodes=nodes))


def infer_rows(weights,rows):return [classify(weights,list(x)) for x,_ in rows]


def run(archive,out,validation_only=False):
    parts,dates,stats=load(archive)
    x,y=xy(parts["train"]);vx,vy=xy(parts["validation"])
    base=DecisionTreeClassifier(max_depth=1,random_state=17,class_weight="balanced").fit(x[:,[0]],y)
    candidates=[]
    for depth in (2,3,4,5,6):
        for weight in (None,"balanced"):
            tree=DecisionTreeClassifier(max_depth=depth,min_samples_leaf=12,random_state=17,class_weight=weight).fit(x,y)
            candidates.append((report(vy,tree.predict(vx)),depth,weight,tree))
    best,degree,weight,tree=max(candidates,key=lambda a:(a[0]["f1"],-a[1],a[2] is None))
    f=model(tree); q=model(tree,True)
    fp,qp=infer_rows(f,parts["validation"]),infer_rows(q,parts["validation"])
    if fp!=list(tree.predict(vx)):raise ValueError("portable float64 tree mismatch")
    keeps=fp==qp; selected=q if keeps else f
    splits={k:dict(records=len(parts[k]),occupied=sum(y for _,y in parts[k]),days=sorted(dates[k]),
                   sha256=sha("".join(f"{key(x)}:{y}\n" for x,y in parts[k]).encode())) for k in FOLDS}
    branches=sum(len(n)==4 for n in f["nodes"])
    r=dict(attribution=CREDIT,data=dict(stats,source=URL,license="CC BY 4.0",zip_sha256=ARCH,member_sha256=MEMBER),splits=splits,
           validation=dict(single_light=report(vy,base.predict(vx[:,[0]])),selected=report(vy,infer_rows(selected,parts["validation"])),
                           threshold_agreement=sum(a==b for a,b in zip(fp,qp))),
           tree=dict(depth=degree,weight=weight,nodes=len(f["nodes"]),threshold_bytes=branches*(4 if keeps else 8),threshold_binary64_bytes=branches*8,threshold_type="binary32" if keeps else "binary64"),
           evaluated_candidates=[dict(metrics=m,depth=d,class_weight=w) for m,d,w,_ in candidates],
           runtime=dict(python=platform.python_version(),numpy=np.__version__,sklearn=sklearn.__version__,platform=platform.system()+" "+platform.machine()))
    if validation_only:return r
    for k in ("train","test"):
        xx,yy=xy(parts[k]);pred=infer_rows(selected,parts[k])
        r[k]=dict(tree=report(yy,pred),single_light=report(yy,base.predict(xx[:,[0]])),unoccupied=report(yy,[0]*len(yy)))
    fixture=list(parts["test"][0][0])
    out.mkdir(parents=True,exist_ok=True)
    for n,v in dict(weights=selected,evaluation=r,example=fixture,**{"example-result":{"occupied":bool(classify(selected,fixture)),"attribution":CREDIT}}).items():
        (out/(n+".json")).write_text(json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+"\n")
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("--output",type=Path,default=Path("verified-run"));p.add_argument("--validation-only",action="store_true");a=p.parse_args(); print(json.dumps(run(a.archive,a.output,a.validation_only),indent=2))
