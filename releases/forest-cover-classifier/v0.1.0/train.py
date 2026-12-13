"""Train CanopyTrace from the frozen UCI Covertype public file."""
import argparse
import gzip
import hashlib
import io
import json
from pathlib import Path
import zipfile

import numpy as np
import sklearn
from sklearn.metrics import balanced_accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.tree import DecisionTreeClassifier
from inference import CLASSES,FIELDS,predict,validate

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DATA="https://archive.ics.uci.edu/static/public/31/covertype.zip"
DATA_GZ_SHA="614360d0257557dd1792834a85a1cdebfadc3c4f30b011d56afee7ffb5b15771"
SEED=2079


def digest(x):
    return hashlib.sha256(x).hexdigest()


def dump(path,x):
    path.write_text(json.dumps(x,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")


def training_data(archive):
    with zipfile.ZipFile(archive) as z:
        info=z.getinfo("covtype.data.gz")
        if info.file_size>12_000_000:
            raise ValueError("Unexpected upstream archive size.")
        gz=z.read(info)
    if digest(gz)!=DATA_GZ_SHA:
        raise ValueError("Covertype source file checksum mismatch.")
    with gzip.GzipFile(fileobj=io.BytesIO(gz)) as gt:
        data=np.loadtxt(gt,dtype=np.int32,delimiter=",",usecols=(*range(10),54))
    # Unique vectors and remove groups whose labels disagree.
    data=np.unique(data,axis=0)
    _,idx,count=np.unique(data[:,:10],axis=0,return_index=True,return_counts=True)
    return data[idx[count==1]]


def score(y,p):
    return {"correct":int(np.count_nonzero(y==p)),"total":len(y),
            "balanced_accuracy":round(float(balanced_accuracy_score(y,p)),8),
            "confusion":confusion_matrix(y,p,labels=list(range(1,8))).tolist()}


def split(d):
    ids=np.arange(len(d)); fit,hold=train_test_split(ids,test_size=.20,stratify=d[:,-1],random_state=SEED)
    train,val=train_test_split(fit,test_size=.20,stratify=d[fit,-1],random_state=SEED+1)
    return [np.sort(s) for s in (train,val,hold)]


def train(archive,out):
    d=training_data(archive)
    train,val,hold=split(d)
    X,y=d[:,:10],d[:,10]
    def make(max_leaves,weight):
        return DecisionTreeClassifier(max_leaf_nodes=max_leaves,min_samples_leaf=40,class_weight=weight,random_state=SEED).fit(X[train],y[train])
    recipes=[(32,None),(100,"balanced"),(192,"balanced"),(352,"balanced")]
    results=[]; models=[]
    for leaves,weight in recipes:
        tree=make(leaves,weight);models.append(tree)
        results.append(dict(leaves=leaves,class_weight=weight,**score(y[val],tree.predict(X[val]))))
    wins=max(range(len(results)),key=lambda j:(results[j]["balanced_accuracy"],-recipes[j][0]))
    model=models[wins]
    baseline=GaussianNB().fit(X[train],y[train])
    majority=int(np.bincount(y[train]).argmax())
    t=model.tree_
    nodes=[]
    for i,f in enumerate(t.feature):
        if int(f)<0:
            nodes.append([int(model.classes_[t.value[i,0].argmax()])])
        else:
            nodes.append([int(f),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])])
    doc=dict(schema="stackweft.cover-tree.v1",inputs=FIELDS,classes=CLASSES,nodes=nodes,attribution=ATTR)
    doc=json.loads(json.dumps(doc)); portable=validate(doc)
    predicted=np.array([predict(portable,dict(zip(FIELDS,map(int,row))))["class_id"] for row in X[hold]])
    assert np.array_equal(model.predict(X[hold]),predicted)
    pack={}
    for name,idx in zip(("train","validation","test"),(train,val,hold)):
        pack[name]=dict(rows=len(idx),sha256=digest(d[idx].astype("<i4").tobytes()))
    ev=dict(attribution=ATTR,source=DATA,source_gzip_sha256=DATA_GZ_SHA,seed=SEED,
            dependencies={"numpy":np.__version__,"scikit-learn":sklearn.__version__},
            splits=pack,validation=results,selected=results[wins],nodes=len(nodes),majority_class=majority,
            training=dict(tree=score(y[train],model.predict(X[train])),gaussian_nb=score(y[train],baseline.predict(X[train]))),
            held_out=dict(tree=score(y[hold],predicted),gaussian_nb=score(y[hold],baseline.predict(X[hold])),
                          majority=score(y[hold],np.full(len(hold),majority))), portable_matches=len(hold))
    out.mkdir(exist_ok=False,parents=True)
    dump(out/"weights.json",doc);dump(out/"evaluation.json",ev)
    sample=next(int(i) for i,p in zip(hold,predicted) if int(y[i])==7 and int(p)==7)
    feat=dict(zip(FIELDS,map(int,X[sample])))
    dump(out/"example.json",feat);dump(out/"example-result.json",predict(portable,feat))
    return ev


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    print(json.dumps(train(a.source,a.out),indent=2))
