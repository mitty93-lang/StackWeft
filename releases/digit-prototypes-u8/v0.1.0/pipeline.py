# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Train StackWeft digit classifiers on the pinned UCI measurements."""
import argparse,csv,hashlib,json,platform,random
from pathlib import Path
import numpy as np

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DATASETS={"optdigits.tra":"e1b683cc211604fe8fd8c4417e6a69f31380e0c61d4af22e93cc21e9257ffedd",
          "optdigits.tes":"6ebb3d2fee246a4e99363262ddf8a00a3c41bee6014c373ed9d9216ba7f651b8"}
DOI="https://doi.org/10.24432/C50P49"


def parse(data):
    rows={};duplicates=0
    for n,row in enumerate(csv.reader(data.decode("ascii").splitlines()),1):
        if len(row)!=65:raise ValueError(f"invalid input row {n}")
        vals=list(map(int,row));x,y=tuple(vals[:-1]),vals[-1]
        if not 0<=y<=9 or min(x)<0 or max(x)>16:raise ValueError(f"out-of-range value on row {n}")
        if x in rows:
            if rows[x]!=y:raise ValueError("conflicting labels for identical inputs")
            duplicates+=1
        rows[x]=y
    return rows,duplicates


def read_source(path, expected):
    data=path.read_bytes()
    if hashlib.sha256(data).hexdigest()!=expected:raise ValueError("dataset hash mismatch")
    return parse(data)


def partitions(root):
    tr,duplicates_train=read_source(root/"optdigits.tra",DATASETS["optdigits.tra"])
    te,duplicates_test=read_source(root/"optdigits.tes",DATASETS["optdigits.tes"])
    overlap=len(tr.keys() & te.keys())
    te={x:y for x,y in te.items() if x not in tr}
    rng=random.Random(811);a,v={},{}
    for y in range(10):
        group=sorted(x for x,c in tr.items() if c==y)
        rng.shuffle(group);k=len(group)//5
        for x in group[:k]:v[x]=y
        for x in group[k:]:a[x]=y
    assert not (a.keys()&v.keys() or a.keys()&te.keys() or v.keys()&te.keys())
    return a,v,te,{"training_duplicates_removed":duplicates_train,"test_duplicates_removed":duplicates_test,"cross_split_duplicates_removed_from_test":overlap}


def arrays(rows):
    return np.asarray(list(rows.keys()),dtype=np.float64)/16,np.asarray(list(rows.values()),dtype=np.int64)


def clusters(rows,k):
    x,y=arrays(rows);vectors=[];labels=[]
    for c in range(10):
        group=x[y==c]
        center=np.mean(group,axis=0)
        if k==1:
            prototypes=center.reshape(1,-1)
        else:
            first=int(np.argmin(((group-center)**2).sum(axis=1)))
            chosen=[group[first]]
            distance=((group-chosen[0])**2).sum(axis=1)
            for _ in range(k-1):
                q=group[int(np.argmax(distance))];chosen.append(q)
                distance=np.minimum(distance,((group-q)**2).sum(axis=1))
            prototypes=np.array(chosen)
            for _ in range(15):
                # Equivalent to squared distances for choosing the nearest centroid.
                z=np.argmin((prototypes**2).sum(axis=1)[None,:]-2*group@prototypes.T,axis=1)
                updated=np.array([group[z==i].mean(axis=0) if np.any(z==i) else prototypes[i] for i in range(k)])
                if np.array_equal(updated,prototypes):break
                prototypes=updated
        vectors.extend([np.round(q,12).tolist() for q in prototypes]);labels.extend([c]*k)
    return {"schema":"stackweft.digits-prototypes.v1","attribution":CREDIT,"scale":16,
            "prototype_count_per_class":k,"vectors":vectors,"labels":labels,
            "norms":[round(sum(v*v for v in vec),12) for vec in vectors]}


def report(m,rows):
    x,y=arrays(rows);p=np.asarray(m["vectors"]);n=np.asarray(m["norms"])
    yp=np.asarray(m["labels"])[np.argmin(n[None,:]-2*x@p.T,axis=1)]
    matrix=[[int(((y==a)&(yp==b)).sum()) for b in range(10)] for a in range(10)]
    return {"correct":int((y==yp).sum()),"total":int(len(y)),"confusion_actual_first":matrix}


def fingerprint(rows):
    return hashlib.sha256(json.dumps(sorted(rows.items()),separators=(",",":")).encode()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data",default=Path("."),type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--initial",action="store_true");p.add_argument("--validation-only",action="store_true");a=p.parse_args()
    tr,va,te,clean=partitions(a.data)
    ks=(1,) if a.initial else (1,2,4,8)
    tuned={k:clusters(tr,k) for k in ks};scores={k:report(m,va) for k,m in tuned.items()}
    chosen=min(scores,key=lambda k:(-scores[k]["correct"],k))
    model=tuned[chosen]
    result={"attribution":CREDIT,"data_doi":DOI,"data_sha256":DATASETS,"validation_seed":811,
            "cleaning":clean,"runtime":{"python":platform.python_version(),"numpy":np.__version__},
            "splits":{k:{"rows":len(v),"sha256":fingerprint(v)} for k,v in (("train",tr),("validation",va),("test",te))},
            "validation":scores,"selected_k":chosen,"selection":"highest validation score; ties use fewer prototypes",
            "comparisons_per_prediction":10*chosen,
            "test_evaluated":False}
    if not (a.initial or a.validation_only):
        result.update(test_evaluated=True,test=report(model,te),baseline_test=report(tuned[1],te))
    a.output.mkdir()
    for n,obj in (("weights.json",model),("evaluation.json",result)):
        (a.output/n).write_text(json.dumps(obj,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,sort_keys=True))

if __name__=="__main__":main()
