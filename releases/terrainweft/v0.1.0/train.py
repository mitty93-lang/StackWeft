"""Fit and export TerrainWeft; use only official Statlog files with pinned bytes."""
import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import fmean
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import f1_score
from sklearn.neighbors import NearestCentroid
from terrain import LABELS,PIN,ROOT,checked_weights,dataset_digest,report,rows,score,vote

OPTIONS=((8,32),(12,32),(16,48))

def fit(x,y,depth,n):
    return RandomForestClassifier(n_estimators=n,max_depth=depth,min_samples_leaf=2,random_state=923,n_jobs=1).fit(x,y)

def unwrap(tree):
    nodes=[]
    for l,r,f,c,values in zip(tree.children_left,tree.children_right,tree.feature,tree.threshold,tree.value):
        nodes.append([list(LABELS)[int(np.argmax(values[0]))]] if l==-1 else [int(f),int(c),int(l),int(r)])
    return nodes

def class_score(y,pred):
    grid={k:dict.fromkeys(LABELS,0) for k in LABELS}
    for a,b in zip(y,pred,strict=True):
        grid[int(a)][int(b)]+=1
    return score(grid)

def run(output):
    for name,sha in PIN.items():
        if dataset_digest(ROOT/"data"/(name+".gz"))!=sha:
            raise ValueError(f"source fingerprint mismatch: {name}")
    training=list(rows(ROOT/"data/sat.trn.gz",True))
    x=np.array([r for r,_ in training]);y=np.array([a for _,a in training])
    cv=StratifiedKFold(n_splits=3,shuffle=True,random_state=672)
    vals=[]
    for d,n in OPTIONS:
        subs=[]
        for sample,val in cv.split(x,y):
            estimated=fit(x[sample],y[sample],d,n)
            trees=checked_weights({"schema":"terrainweft.forest.v1","classes":list(LABELS),"forest":[unwrap(est.tree_) for est in estimated.estimators_]})
            predicted=[vote(trees,row)[0] for row in x[val]]
            subs.append(f1_score(y[val],predicted,average="macro"))
        vals.append({"max_depth":d,"trees":n,"mean_macro_f1":round(fmean(subs),8),"fold_macro_f1":[round(s,8) for s in subs]})
    selected=max(vals,key=lambda o:o["mean_macro_f1"])
    tuned=fit(x,y,selected["max_depth"],selected["trees"])
    model={"schema":"terrainweft.forest.v1","classes":list(LABELS),"forest":[unwrap(est.tree_) for est in tuned.estimators_]}
    trees=checked_weights(model)
    # Confirm export retains each individual sklearn tree label for every held-out input.
    held=list(rows(ROOT/"data/sat.tst.gz",True))
    h=np.array([r for r,_ in held]);actual=[k for _,k in held]
    for est,tree in zip(tuned.estimators_,trees,strict=True):
        assert [list(LABELS)[int(k)] for k in est.predict(h)]==[vote([tree],row)[0] for row,_ in held]
    verification=report(trees,held,3)["metrics"]
    baseline=class_score(actual,NearestCentroid().fit(x,y).predict(h))
    frequent=Counter(y).most_common(1)[0][0]
    evidence={"dataset_sha256":PIN,"sklearn":sklearn.__version__,"training_records":len(y),
              "selection":"3 train-only stratified random folds, select mean macro F1; package hard vote forest",
              "search":vals,"selected":selected,"test":verification,"centroid_baseline_test":baseline,
              "majority_baseline_test":class_score(actual,[frequent]*len(actual)),
              "holdout_tree_label_parity_pairs":len(held)*len(trees),
              "cross_split_identical_windows":len(set(map(tuple,x))&set(map(tuple,h)))}
    output.mkdir(parents=True,exist_ok=True)
    for name,obj in (("weights.json",model),("evaluation.json",evidence)):
        (output/name).write_text(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")
    return evidence

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=Path)
    print(json.dumps(run(p.parse_args().output),sort_keys=True))
