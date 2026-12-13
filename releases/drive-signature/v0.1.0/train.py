"""Reproduce training, blocked evaluation and complete prototype weight export."""
import argparse,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import warnings
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,balanced_accuracy_score,confusion_matrix
from sklearn.preprocessing import StandardScaler
from inference import ATTR,DIM,LABELS,predict,validate

URL="https://archive.ics.uci.edu/static/public/325/dataset+for+sensorless+drive+diagnosis.zip"
ARCHIVE="fbce04b326362156f007838cec6b12ab462113a467e7cc529f43471065460c77"
MEMBER="366b8c5c564a5a4d07600db9180d2871f51489104b554f6320781514059f35a9"
SEED=227
GAP=64
SPLITS=("train","validation","test")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def load(path):
    data=path.read_bytes()
    if sha(data)!=ARCHIVE:
        raise ValueError("UCI archive SHA-256 differs")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        part=z.read("Sensorless_drive_diagnosis.txt")
    if sha(part)!=MEMBER:
        raise ValueError("UCI data SHA-256 differs")
    matrix=np.loadtxt(io.BytesIO(part))
    if matrix.shape!=(58509,49) or not np.isfinite(matrix).all() or np.unique(matrix[:,-1]).tolist()!=LABELS:
        raise ValueError("unexpected dataset")
    return matrix[:,:-1], matrix[:,-1].astype(int)


def split(x,y):
    result={k:[] for k in SPLITS}; seen=set(); omitted=0
    # Class-conditional contiguous sections of original row order with guard gaps;
    # the source supplies no acquisition IDs, so do not infer independent drives.
    for lab in LABELS:
        idx=np.flatnonzero(y==lab); a=int(.6*len(idx));b=int(.8*len(idx))
        for k, subset in zip(SPLITS,(idx[:a-GAP],idx[a+GAP:b-GAP],idx[b+GAP:])):
            for i in subset:
                key=x[i].astype("<f8").tobytes()
                if key in seen:
                    continue
                seen.add(key);result[k].append(int(i))
        omitted+=4*GAP
    return {k:np.asarray(v,dtype=int) for k,v in result.items()},omitted


def fit(x,y,C):
    s=StandardScaler().fit(x)
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        clf=LogisticRegression(C=C,max_iter=1800,tol=1e-5,random_state=SEED).fit(s.transform(x),y)
    return validate(dict(schema="stackweft.drive-logistic.v1",attribution=ATTR,
        labels=clf.classes_.tolist(),mean=s.mean_.tolist(),scale=s.scale_.tolist(),
        coef=clf.coef_.tolist(),intercepts=clf.intercept_.tolist()))


def batch(w,x):
    z=(x-np.asarray(w["mean"]))/np.asarray(w["scale"])
    logits=z@np.asarray(w["coef"]).T+np.asarray(w["intercepts"])
    return np.argmax(logits,axis=1)+1


def baseline(x,y,observations):
    s=StandardScaler().fit(x)
    reference=s.transform(x)
    z=s.transform(observations)
    centers=np.array([reference[y==i].mean(axis=0) for i in LABELS])
    distances=(centers*centers).sum(axis=1)[None,:]-2*z@centers.T
    return np.argmin(distances,axis=1)+1


def stats(y,p):
    return {"correct":int(np.sum(y==p)),"total":len(y),
        "accuracy":round(float(accuracy_score(y,p)),8),
        "balanced_accuracy":round(float(balanced_accuracy_score(y,p)),8),
        "confusion":confusion_matrix(y,p,labels=LABELS).tolist()}


def run(input_path,out):
    x,y=load(input_path); split_ids,omitted=split(x,y)
    train,val,test=[split_ids[k] for k in SPLITS]
    models={n:fit(x[train],y[train],n) for n in (0.03,0.3,1.0)}
    validation={str(n):stats(y[val],batch(w,x[val])) for n,w in models.items()}
    chosen=max(models,key=lambda n:(validation[str(n)]["balanced_accuracy"],-n))
    w=models[chosen]; predicted=batch(w,x[test])
    portable=np.asarray([predict(w,row.tolist())["condition_id"] for row in x[test]])
    if not np.array_equal(portable,predicted):
        raise ValueError("portable inference differs on holdout")
    first=x[test[0]].tolist()
    results={"method":"Class-conditional contiguous blocks in upstream row order; 64-row guard on either side; exact feature deduplication.",
             "data_source":URL,"archive_sha256":ARCHIVE,"member_sha256":MEMBER,
             "guard_rows_omitted":omitted,"seed":SEED,"selected_C":chosen,"dependencies":{"numpy":np.__version__,"scikit_learn":sklearn.__version__},
             "splits":{k:{"rows":len(v),"index_sha256":sha(v.astype("<i8").tobytes())} for k,v in split_ids.items()},
             "validation":validation,"test":{"model":stats(y[test],portable),
                  "single_centroid":stats(y[test],baseline(x[train],y[train],x[test])),
                  "majority":stats(y[test],np.full(len(test),np.argmax(np.bincount(y[train]))))},
             "data_license":"CC BY 4.0","portable_agreement":int(np.sum(portable==predicted))}
    out.mkdir(parents=True,exist_ok=True)
    for name,value in (("weights",w),("evaluation",results),("example",first),("example-result",predict(w,first))):
        (out/f"{name}.json").write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n")
    return results


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    args=p.parse_args();result=run(args.archive,args.output)
    print(json.dumps({k:{i:x for i,x in v.items() if i!="confusion"} for k,v in result["test"].items()},indent=2))
