"""Reproduce the fixed-split Dry Bean benchmark. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import platform
from zipfile import ZipFile
os.environ["OPENBLAS_NUM_THREADS"]="1"
os.environ["OMP_NUM_THREADS"]="1"
import numpy as np
from inference import CREDIT,FEATURES,CLASSES,D,UPPER,SCHEMA,classify,validate

URL="https://archive.ics.uci.edu/static/public/602/dry+bean+dataset.zip"
ZIP_HASH="0a64eff5be87f48c3dbbfc0a12a56c5d5b5167ef8e61cd45d69b3e7c7130c06f"
SOURCE_HASH="b2a4a76a2aedfb8ed415adfc1bfc70b5f202cb00cb72e500766e364c14834014"
NAMES=("train","validation","test")
LAM=(0.01,0.05,0.15,0.35,0.65,1.0)


def sha(x):return hashlib.sha256(x).hexdigest()
def key(x):return ",".join(v.hex() for v in x)
def dump(p,x):p.write_text(json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")


def fields(path):
    if not path.is_file():raise ValueError("expected pinned UCI archive")
    with path.open("rb") as f:raw=f.read(9*1024*1024)
    if sha(raw)!=ZIP_HASH:raise ValueError("archive digest mismatch")
    with ZipFile(BytesIO(raw)) as z:b=z.read("DryBeanDataset/Dry_Bean_Dataset.arff")
    if sha(b)!=SOURCE_HASH:raise ValueError("ARFF digest mismatch")
    data=b.decode("ascii").split("@DATA\n",1)[1]
    seen={}
    count=0
    for line in data.splitlines():
        if not line.strip():continue
        parts=line.split(",")
        x=tuple(float(v) for v in parts[:-1]); label=parts[-1].strip()
        if len(x)!=D or label not in CLASSES or any(not -1e9<=v<=1e9 for v in x):
            raise ValueError("invalid source row")
        count+=1
        seen.setdefault(x,set()).add(label)
    rows=[(x,CLASSES.index(next(iter(ys)))) for x,ys in sorted(seen.items()) if len(ys)==1]
    return rows,{"rows":count,"unique_usable":len(rows),"conflicting_groups":sum(len(y)>1 for y in seen.values())}


def partition(rows):
    parts={k:[] for k in NAMES}
    for x,y in rows:
        h=int(sha(("stackweft-drybean-v1:"+key(x)).encode())[:8],16)%10
        parts[NAMES[0 if h<6 else 1 if h<8 else 2]].append((x,y))
    keys=[{key(x) for x,_ in parts[k]} for k in NAMES]
    assert not (keys[0]&keys[1] or keys[0]&keys[2] or keys[1]&keys[2])
    return parts


def xy(rows):return np.array([x for x,y in rows]),np.array([y for x,y in rows])


def terms(x,m,s):
    z=(x-m)/s
    return np.column_stack([np.ones(len(z)),z,*[z[:,i]*z[:,j] for i,j in UPPER]])


def coefficients(x,y,lam,prototype=False):
    result=[]
    for c in range(len(CLASSES)):
        samples=x[y==c]
        mean=samples.mean(axis=0)
        cov=np.eye(D) if prototype else (1-lam)*np.cov(samples,rowvar=False,bias=True)+lam*np.eye(D)
        precision=np.linalg.inv(cov)
        _,logdet=np.linalg.slogdet(cov)
        prior=np.log(len(samples)/len(x))
        bias=-0.5*(mean@precision@mean+logdet)+prior
        linear=precision@mean
        quad=[-0.5*precision[i,i] if i==j else -precision[i,j] for i,j in UPPER]
        result.append([bias,*linear,*quad])
    return np.array(result)


def report(labels,pred):
    confusion=np.zeros((len(CLASSES),len(CLASSES)),dtype=int)
    np.add.at(confusion,(labels,pred),1)
    f=[]
    for i in range(len(CLASSES)):
        denom=confusion[i].sum()+confusion[:,i].sum()
        f.append(2*confusion[i,i]/denom if denom else 0.)
    return {"records":len(labels),"correct":int(confusion.trace()),"macro_f1":round(float(np.mean(f)),8),
            "confusion":confusion.tolist()}


def run(source,out,val_only=False):
    raw,info=fields(source)
    parts=partition(raw)
    x,y=xy(parts["train"]); vx,vy=xy(parts["validation"])
    m,s=x.mean(axis=0),x.std(axis=0)
    z=(x-m)/s; vt=terms(vx,m,s)
    base=coefficients(z,y,1,prototype=True)
    candidates=[(lam,coefficients(z,y,lam)) for lam in LAM]
    scored=[(lam,a,report(vy,np.argmax(vt@a.T,axis=1))) for lam,a in candidates]
    lam,f,_=max(scored,key=lambda item:(item[2]["macro_f1"],item[0]))
    q=f.astype(np.float32).astype(np.float64)
    mf=np.argmax(vt@f.T,axis=1);mq=np.argmax(vt@q.T,axis=1)
    model=validate(dict(schema=SCHEMA,attribution=CREDIT,features=FEATURES,classes=CLASSES,mean=m.tolist(),scale=s.tolist(),coef=q.tolist()))
    r=dict(attribution=CREDIT,source=dict(info,archive_sha256=ZIP_HASH,data_sha256=SOURCE_HASH,url=URL,license="CC BY 4.0"),
           splits={k:dict(records=len(parts[k]),counts=dict(Counter(CLASSES[y] for _,y in parts[k])),
                   sha256=sha("".join(f"{key(x)}:{y}\n" for x,y in parts[k]).encode())) for k in NAMES},
           selected_regularization=lam,validation_candidates={str(reg):v for reg,_,v in scored},
           validation={"prototype":report(vy,np.argmax(vt@base.T,axis=1)),"float64":report(vy,mf),
                       "float32":report(vy,mq),"decisions_agree":int(np.sum(mf==mq))},
           raw_coefficient_bytes={"binary64":int(f.size*8),"binary32":int(q.size*4)},
           runtime=dict(python=platform.python_version(),numpy=np.__version__,platform=platform.system()+" "+platform.machine()))
    if val_only:return r
    for k in ("train","test"):
        xx,yy=xy(parts[k]); t=terms(xx,m,s)
        preds={"float32":np.argmax(t@q.T,axis=1),"prototype":np.argmax(t@base.T,axis=1)}
        if k=="test":
            native=[CLASSES.index(classify(model,row.tolist())) for row in xx]
            if list(preds["float32"])!=native:raise ValueError("portable inference disagrees with vectorized test")
        r[k]={name:report(yy,pp) for name,pp in preds.items()}
    sample=list(parts["test"][0][0])
    out.mkdir(parents=True,exist_ok=True)
    for name,value in (("weights",model),("example",sample),("example-result",{"class":classify(model,sample),"attribution":CREDIT}),("evaluation",r)):
        dump(out/(name+".json"),value)
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("dataset",type=Path);p.add_argument("--output",type=Path,default=Path("verified-run"))
    p.add_argument("--validation-only",action="store_true")
    a=p.parse_args(); print(json.dumps(run(a.dataset,a.output,a.validation_only),indent=2))
