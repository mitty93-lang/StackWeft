"""Train and reproduce the Page Blocks historical benchmark. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
from zipfile import ZipFile
import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.tree import DecisionTreeClassifier
from inference import CREDIT,SCHEMA,CLASSES,FEATURES,vector,classify,validate

URL="https://archive.ics.uci.edu/static/public/78/page+blocks+classification.zip"
ARCH="b766faf029e05afd8c3969376fbdd01e377c7580eb88262772aa9c9e02fe28bf"
MEMBER="399ece75ff0f97cfb8ae536448448a9e7d1836b63980690284cb2fc3c02b1dc6"
DATA="52058b6e19ba797b5e80ae6454ebb3b7a25016787e668dd3203393c236d22c78"
SEED=37
NAMES=("train","validation","test")


def sha(x):return hashlib.sha256(x).hexdigest()
def key(x):return ",".join(float(v).hex() for v in x)


def load(path):
    if not path.is_file():raise ValueError("expected pinned UCI ZIP")
    with path.open("rb") as f:raw=f.read(2*1024*1024)
    if sha(raw)!=ARCH:raise ValueError("UCI ZIP hash mismatch")
    with ZipFile(io.BytesIO(raw)) as z:data=z.read("page-blocks.data.Z")
    if sha(data)!=MEMBER:raise ValueError("compressed member hash mismatch")
    decoded=subprocess.run(["gzip","-dc"],input=data,capture_output=True,check=True,timeout=15).stdout
    if sha(decoded)!=DATA:raise ValueError("decompressed member hash mismatch")
    groups={};total=0
    for line in decoded.decode("ascii").splitlines():
        if not line.strip():continue
        *xs,ys=line.split()
        x=tuple(vector([float(v) for v in xs])); y=int(ys)-1;total+=1
        if y not in range(5):raise ValueError("unknown class")
        groups.setdefault(x,set()).add(y)
    return [(x,next(iter(y))) for x,y in sorted(groups.items()) if len(y)==1],dict(url=URL,license="CC BY 4.0",archive_sha256=ARCH,member_sha256=MEMBER,csv_equivalent_sha256=DATA,input_rows=total,conflicting_vectors=sum(len(y)>1 for y in groups.values()))


def split(rows):
    d={k:[] for k in NAMES}
    for x,y in rows:
        v=int(sha(("stackweft-page-blocks-v1:"+key(x)).encode())[:8],16)%10
        d[NAMES[0 if v<6 else 1 if v<8 else 2]].append((x,y))
    a,b,c=({x for x,_ in d[k]} for k in NAMES)
    if a&b or b&c or a&c:raise ValueError("vector split overlap")
    return d


def stats(y,p):
    mat=np.zeros((5,5),dtype=int); np.add.at(mat,(y,p),1)
    v=[2*mat[i,i]/(mat[i].sum()+mat[:,i].sum()) if (mat[i].sum()+mat[:,i].sum()) else 0 for i in range(5)]
    return dict(records=len(y),correct=int(np.trace(mat)),macro_f1=round(float(np.mean(v)),8),matrix=mat.tolist())


def xy(r):return np.array([x for x,_ in r]),np.array([y for _,y in r])


def export(clf):
    forest=[]
    estimators=clf.estimators_ if hasattr(clf,"estimators_") else [clf]
    for est in estimators:
        t=est.tree_; ns=[]
        for i,f in enumerate(t.feature):
            if f<0:
                v=t.value[i][0]; counts=np.rint(v/v.sum()*65535).astype(int)
                ns.append(counts.tolist())
            else:ns.append([int(f),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])])
        forest.append(ns)
    return validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,classes=CLASSES,forest=forest,weight_encoding="uint16-leaf-probabilities"))


def run(path,out,validation_only=False):
    rows,info=load(path); parts=split(rows);tr,va,te=[parts[k] for k in NAMES]
    x,y=xy(tr);vx,vy=xy(va)
    baseline=DecisionTreeClassifier(max_depth=7,min_samples_leaf=3,random_state=SEED).fit(x,y)
    candidates=[]
    for n,depth in ((5,6),(7,7),(9,8)):
        for balanced in (False,True):
            c=ExtraTreesClassifier(n_estimators=n,max_depth=depth,min_samples_leaf=3,n_jobs=1,random_state=SEED,
                                   class_weight="balanced" if balanced else None).fit(x,y)
            sc=stats(vy,c.predict(vx))
            candidates.append((sc,n,depth,balanced,c))
    best,n,depth,bal,clf=max(candidates,key=lambda r:(r[0]["macro_f1"],-r[1],-r[2],not r[3]))
    m=export(clf)
    compact=[classify(m,list(x)) for x,_ in va]
    full=clf.predict(vx)
    leaves=sum(len(node)==5 for tree in m["forest"] for node in tree)
    r=dict(attribution=CREDIT,data=dict(info,unique_usable=len(rows)),selected=dict(trees=n,depth=depth,balanced=bal),
        splits={k:dict(records=len(part),counts=dict(Counter(CLASSES[y] for _,y in part)),sha256=sha("".join(f"{key(x)}:{y}\n" for x,y in part).encode())) for k,part in parts.items()},
        validation=dict(baseline=stats(vy,baseline.predict(vx)),full=best,compact=stats(vy,compact),decisions_agree=sum(int(a==b) for a,b in zip(full,compact))),
        candidates=[dict(trees=n,depth=d,balanced=b,metrics=s) for s,n,d,b,_ in candidates],
        leaf_bytes=dict(binary64=leaves*5*8,uint16=leaves*5*2),runtime=dict(python=platform.python_version(),numpy=np.__version__,sklearn=sklearn.__version__,platform=platform.system()+" "+platform.machine()))
    if validation_only:return r
    for k in ("train","test"):
        xx,yy=xy(parts[k]); pp=[classify(m,list(x)) for x,_ in parts[k]]; majority=int(np.bincount(y).argmax())
        r[k]=dict(compact=stats(yy,pp),baseline=stats(yy,baseline.predict(xx)),majority=stats(yy,[majority]*len(yy)))
    example=list(te[0][0]);out.mkdir(parents=True,exist_ok=True)
    for f,obj in dict(weights=m,example=example,evaluation=r,**{"example-result":{"class":CLASSES[classify(m,example)],"attribution":CREDIT}}).items():
        (out/(f+".json")).write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n")
    return r

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("--output",type=Path,default=Path("verified-run"));p.add_argument("--validation-only",action="store_true");a=p.parse_args()
    print(json.dumps(run(a.archive,a.output,a.validation_only),indent=2))
