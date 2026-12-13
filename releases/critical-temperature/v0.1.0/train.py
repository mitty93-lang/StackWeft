"""Train CriticalWeft privately from the hashed UCI superconductivity archive."""
import argparse
import csv
import hashlib
from io import TextIOWrapper
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import sklearn
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupShuffleSplit
from sklearn.preprocessing import StandardScaler
from inference import ATTR,validate,predict

SOURCE="https://archive.ics.uci.edu/static/public/464/superconductivty+data.zip"
SHA="87f4490d73390ff94ee01dbf0d7d32abc80b22f2c803d471765cfc46a9f6371e"
SEED=2185


def sha(b):return hashlib.sha256(b).hexdigest()


def acquire(path):
    if sha(path.read_bytes())!=SHA:raise ValueError('Archive checksum mismatch')
    with ZipFile(path) as z:
        rx=csv.reader(TextIOWrapper(z.open('train.csv')));rf=csv.reader(TextIOWrapper(z.open('unique_m.csv')))
        hx=next(rx);hf=next(rf)
        if len(hx)!=82 or hx[-1]!='critical_temp' or hf[-2:]!=['critical_temp','material']:
            raise ValueError('Invalid headers')
        x=[];y=[];groups=[];source_count=0; seen={}
        for features,row in zip(rx,rf,strict=True):
            source_count+=1
            value=float(features[-1])
            if value!=float(row[-2]) or not 0<=value<=300:
                raise ValueError('Upstream tables do not match')
            vector=tuple(map(float,features[:-1]))
            if len(vector)!=81 or not all(np.isfinite(vector)):raise ValueError('Bad row')
            group='/'.join(el for el,v in zip(hf[:-2],row[:-2]) if float(v)>0)
            if not group:raise ValueError('Unknown elements')
            # Retain independent repeated measurements inside one element family; exclude
            # feature vectors if the same encoded vector occurs in multiple families.
            seen.setdefault(vector,set()).add(group)
            x.append(vector);y.append(value);groups.append(group)
    if source_count!=21263:raise ValueError('Unexpected sample total')
    keep=np.array([len(seen[x0])==1 for x0 in x])
    return hx[:-1],np.array(x)[keep],np.array(y)[keep],np.array(groups)[keep],source_count,int(sum(~keep))


def measure(y,p):
    d=y-p
    return dict(total=len(y),mae_k=round(float(np.mean(abs(d))),8),
                rmse_k=round(float(np.sqrt(np.mean(d*d))),8))


def main(source, output):
    names,X,y,g,n,removed=acquire(source)
    tmp,test=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=SEED).split(X,y,g))
    train_i,val_i=next(GroupShuffleSplit(n_splits=1,test_size=.20,random_state=SEED+1).split(X[tmp],y[tmp],g[tmp]))
    train=np.sort(tmp[train_i]);valid=np.sort(tmp[val_i]);test=np.sort(test)
    assert all(not (set(g[a])&set(g[b])) for a,b in ((train,valid),(train,test),(valid,test)))
    choices=[]
    for leaves in (16,32,64):
        m=ExtraTreesRegressor(n_estimators=24,max_leaf_nodes=leaves,min_samples_leaf=4,random_state=SEED,n_jobs=1).fit(X[train],y[train])
        choices.append((m,dict(leaves=leaves,**measure(y[valid],m.predict(X[valid])))))
    m,best=min(choices,key=lambda z:(z[1]['mae_k'],z[1]['leaves']))
    scale=StandardScaler().fit(X[train])
    r=Ridge(alpha=10).fit(scale.transform(X[train]),y[train])
    best_trees=[]
    for e in m.estimators_:
        t=e.tree_
        best_trees.append([[int(t.feature[i]),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])]
                           if t.children_left[i]>=0 else [float(t.value[i,0,0])] for i in range(t.node_count)])
    w=validate(dict(schema='stackweft.critical-weft.v1',features=names,trees=best_trees,attribution=ATTR))
    examples=[dict(zip(names,map(float,row))) for row in X[test]]
    p=np.array([predict(w,row)['critical_temperature_k'] for row in examples])
    delta=float(np.max(abs(p-m.predict(X[test]))));assert delta<=5.1e-9
    s={}
    for name,a in zip(('train','validation','test'),(train,valid,test)):
        packed=X[a].astype('<f8').tobytes()+y[a].astype('<f8').tobytes()+('\n'.join(g[a])).encode()
        s[name]=dict(rows=len(a),groups=len(set(g[a])),sha256=sha(packed))
    result=dict(attribution=ATTR,archive_sha256=SHA,source_url=SOURCE,source_rows=n,excluded_cross_group_rows=removed,
      grouping='Identical element sets from published composition columns; composition is split-only, never a predictor',
      splits=s,seed=SEED,dependencies={'numpy':np.__version__,'scikit_learn':sklearn.__version__},
      train=measure(y[train],m.predict(X[train])),validation=best,
      candidate_validation=[v for _,v in choices],
      test=dict(model=measure(y[test],p),ridge=measure(y[test],r.predict(scale.transform(X[test])).clip(0,300)),
                median=measure(y[test],np.full(len(test),np.median(y[train]))),portable_max_delta_k=delta))
    output.mkdir(exist_ok=True,parents=True)
    for k,doc in [('weights',w),('evaluation',result),('example',examples[0]),('example-result',predict(w,examples[0]))]:
        (output/(k+'.json')).write_text(json.dumps(doc,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
    main(a.archive,a.out)
