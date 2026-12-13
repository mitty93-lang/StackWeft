"""Steel Fault Triage training. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import confusion_matrix,f1_score
from sklearn.tree import DecisionTreeClassifier
from inference import CREDIT,SCHEMA,FEATURES,CLASSES,vector,predict,validate

ARCH="cb8eb9859198b63f053e443513036b401746fa517ef58bd17c846c6741c93919"
URL="https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip"
NAMES=("train","validation","test")
def sha(b):return hashlib.sha256(b).hexdigest()
def key(x):return ",".join(v.hex() for v in x)


def load(p):
    with p.open("rb") as f: raw=f.read(1_000_001)
    if sha(raw)!=ARCH:raise ValueError("source archive digest mismatch")
    with ZipFile(io.BytesIO(raw)) as z:data=z.read("Faults.NNA")
    obs={}
    for line in data.decode().splitlines():
        row=line.split()
        if not row:continue
        v=tuple(vector([float(s) for s in row[:27]]))
        a=[int(x) for x in row[27:]]
        if len(a)!=7 or sum(a)!=1 or set(a)-{0,1}:raise ValueError("invalid one-hot target")
        obs.setdefault(v,set()).add(a.index(1))
    parts={k:[] for k in NAMES}
    for v,ys in sorted(obs.items()):
        if len(ys)!=1:continue
        b=int(sha(("steel-faults-stackweft-v1:"+key(v)).encode())[:8],16)%10
        parts[NAMES[0 if b<6 else 1 if b<8 else 2]].append((v,next(iter(ys))))
    if any(len({y for _,y in data})!=7 for data in parts.values()):
        raise ValueError("a split is missing a class")
    return parts,sha(data),sum(len(y)>1 for y in obs.values())


def arrays(rows):
    return np.array([v for v,_ in rows],dtype=np.float32),np.array([y for _,y in rows])


def scores(y,p):
    mat=confusion_matrix(y,p,labels=range(7))
    return dict(records=len(y),correct=int(np.trace(mat)),macro_f1=round(float(f1_score(y,p,labels=range(7),average="macro",zero_division=0)),8),matrix=mat.tolist())


def export(model):
    out=[]
    for e in model.estimators_:
        t=e.tree_
        out.append([[int(t.feature[i]),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])]
                    if t.feature[i]>=0 else np.rint(t.value[i][0]*65535).astype(int).tolist()
                    for i in range(t.node_count)])
    return validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,classes=CLASSES,
                         forest=out,weight_encoding="uint16-leaf-probabilities"))


def run(p,out):
    data,digest,conflicts=load(p); x,y=arrays(data["train"]);vx,vy=arrays(data["validation"])
    baseline=DecisionTreeClassifier(max_depth=5,min_samples_leaf=4,random_state=44).fit(x,y)
    candidates=[]
    for nt,d in ((9,5),(13,7),(17,8)):
        m=RandomForestClassifier(n_estimators=nt,max_depth=d,min_samples_leaf=4,class_weight="balanced_subsample",n_jobs=1,random_state=44).fit(x,y)
        v=scores(vy,m.predict(vx));candidates.append((v,nt,d,m))
    best,n,d,m=max(candidates,key=lambda r:(r[0]["macro_f1"],-r[1],-r[2]))
    w=export(m);results={}
    for part in ("validation","test"):
        xx,yy=arrays(data[part]); predictions=[predict(w,row.tolist(),0.10) for row in xx]
        labels=np.array([CLASSES.index(p["class"]) for p in predictions]);accepted=np.array([p["decision"]=="ranked" for p in predictions])
        results[part]=dict(compact=scores(yy,labels),float=scores(yy,m.predict(xx)),baseline=scores(yy,baseline.predict(xx)),
                           ranked=int(sum(accepted)),ranked_correct=int(sum((yy==labels)&accepted)),
                           float_agreement=int(sum(labels==m.predict(xx))))
    ev=dict(source=dict(url=URL,sha256=ARCH,member_sha256=digest,license="CC BY 4.0"),splits={k:dict(records=len(v),sha256=sha("".join(f"{key(a)}:{b}\n" for a,b in v).encode()),counts=dict(Counter(CLASSES[y] for _,y in v))) for k,v in data.items()},
            conflicts_excluded=conflicts,selected=dict(trees=n,depth=d,review_margin=0.10),
            candidates=[dict(trees=nt,depth=depth,metrics=v) for v,nt,depth,_ in candidates],results=results,attribution=CREDIT)
    example=list(data["test"][0][0]);out.mkdir(parents=True,exist_ok=True)
    for name,obj in [("weights",w),("evaluation",ev),("example",example),("example-result",predict(w,example,.10))]:
        (out/(name+".json")).write_text(json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
    return ev


if __name__=="__main__":
    print(CREDIT,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();print(json.dumps(run(a.archive,a.out),indent=2))
