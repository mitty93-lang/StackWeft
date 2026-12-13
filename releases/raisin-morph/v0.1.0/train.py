"""Reproduce RaisinMorph; no network access. See DATA-NOTICE.md."""
from collections import defaultdict
import hashlib
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import sklearn
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from inference import ATTR,FIELDS,LABELS,features,predict,probability,validate

URL="https://archive.ics.uci.edu/static/public/850/raisin.zip"
ARCHIVE="5d516c040923fd154ecf85e31b6e1b5a096724fa0e68d588c33fb5a2f0c3e5db"
ARFF="8a33803b5961650225150740fa09fa31ee8875266277c7ac3291e2a3ee351814"
SEED="raisinmorph-split-v1"
C_VALUES=(.03,.1,.3,1.,3.,10.)


def digest(b): return hashlib.sha256(b).hexdigest()
def encoding(x): return json.dumps(x,separators=(",",":"),allow_nan=False).encode()


def load(path):
    raw=Path(path).read_bytes()
    if digest(raw)!=ARCHIVE: raise ValueError("Unexpected UCI archive hash")
    with ZipFile(BytesIO(raw)) as z:
        with ZipFile(BytesIO(z.read("Raisin_Dataset.zip"))) as f:
            arff=f.read("Raisin_Dataset/Raisin_Dataset.arff")
    if digest(arff)!=ARFF: raise ValueError("Unexpected ARFF hash")
    data=[]
    for line in arff.decode("utf-8").split("@data",1)[1].splitlines():
        if not line.strip() or line.startswith("%"): continue
        fields=line.strip().split(",")
        if len(fields)!=8 or fields[-1] not in LABELS: raise ValueError("Unexpected record")
        row=tuple(float(t) for t in fields[:-1])
        features(dict(zip(FIELDS,row)))
        data.append((row,LABELS.index(fields[-1])))
    if len(data)!=900: raise ValueError("Unexpected record count")
    return data


def partition(rows):
    grouped=defaultdict(set)
    for x,y in rows: grouped[x].add(y)
    final=[]
    for tag in (0,1):
        d=[(x,tag) for x,y in grouped.items() if y=={tag}]
        d.sort(key=lambda v:digest(SEED.encode()+encoding(v[0])))
        n=len(d); i=int(.64*n); j=int(.80*n)
        final.append([d[:i],d[i:j],d[j:]])
    return [sorted(final[0][i]+final[1][i]) for i in range(3)],dict(unique_vectors=len(grouped),conflicting_vectors=sum(len(l)>1 for l in grouped.values()))


def matrix(rows,indexes):
    return np.array([[a[i] for i in indexes] for a,y in rows],dtype=float),np.array([y for a,y in rows],dtype=int)


def fit(train,indexes,c):
    X,y=matrix(train,indexes)
    s=StandardScaler().fit(X)
    m=LogisticRegression(C=c,solver="lbfgs",max_iter=3000,tol=1e-10).fit(s.transform(X),y)
    return s,m


def metrics(y,p):
    p=np.array(p)>=.5
    cm=[[int(np.count_nonzero((y==i)&(p==j))) for j in range(2)] for i in range(2)]
    return {"total":len(y),"correct":int(np.count_nonzero(y==p)),"accuracy":round(float(np.mean(y==p)),8),
            "balanced_accuracy":round(sum(cm[i][i]/sum(cm[i]) for i in range(2))/2,8),"confusion":cm}


def select(train,valid,index):
    X,y=matrix(valid,index)
    tried=[]
    selection=[]
    for c in C_VALUES:
        s,m=fit(train,index,c)
        result=metrics(y,m.predict_proba(s.transform(X))[:,1])
        tried.append({"C":c,**result})
        selection.append((s,m))
    winner=max(range(len(tried)),key=lambda j:(tried[j]["balanced_accuracy"],-tried[j]["C"]))
    return selection[winner],tried,tried[winner]


def main(archive,dest):
    (train,valid,test),group=partition(load(archive))
    assert all(not ({r[0] for r in a}&{r[0] for r in b}) for a,b in ((train,valid),(train,test),(valid,test)))
    i=tuple(range(7)); (s,m), trials, best=select(train,valid,i)
    (sb,mb), btrials, bbest=select(train,valid,(0,))
    X,y=matrix(test,i); xb,_=matrix(test,(0,))
    weights=dict(schema="stackweft.raisin-logistic.v1",features=list(FIELDS),labels=list(LABELS),attribution=ATTR,
                 mean=list(s.mean_),scale=list(s.scale_),coef=list(m.coef_[0]),intercept=float(m.intercept_[0]))
    w=validate(json.loads(encoding(weights)))
    ref=m.predict_proba(s.transform(X))[:,1]
    portable=[probability(w,dict(zip(FIELDS,x))) for x,label in test]
    error=float(np.max(np.abs(ref-np.array(portable))))
    assert error<=1e-12
    result=dict(data_url=URL,archive_sha256=ARCHIVE,arff_sha256=ARFF,attribution=ATTR,dependencies={"numpy":np.__version__,"scikit_learn":sklearn.__version__},
                preprocessing=dict(group,method="Exact-feature deduplication; conflicting labels excluded; stratified SHA-256 ordering",
                                   seed=SEED,retained=len(train)+len(valid)+len(test)),
                splits={k:dict(rows=len(a),sha256=digest(encoding(a))) for k,a in zip(("train","validation","test"),(train,valid,test))},
                validation=dict(model_candidates=trials,area_only_candidates=btrials,selected_model=best,selected_area_only=bbest),
                training=metrics(matrix(train,i)[1],m.predict_proba(s.transform(matrix(train,i)[0]))[:,1]),
                test=dict(model=metrics(y,portable),area_only=metrics(y,mb.predict_proba(sb.transform(xb))[:,1]),
                          majority=metrics(y,np.repeat(float(np.mean(matrix(train,i)[1])>.5),len(y))),
                          portable_max_score_delta=error))
    dest=Path(dest); dest.mkdir(parents=True,exist_ok=True)
    sample=dict(zip(FIELDS,test[0][0]))
    for n,doc in (("weights",weights),("evaluation",result),("example",sample),("example-result",predict(w,sample))):
        (dest/(n+".json")).write_text(json.dumps(doc,sort_keys=True,indent=2)+"\n")
    return result


if __name__=="__main__":
    print(json.dumps(main(*sys.argv[1:]),indent=2,sort_keys=True))
