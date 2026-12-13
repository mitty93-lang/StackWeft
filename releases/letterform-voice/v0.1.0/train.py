"""ISOLET measured speech-feature classifier. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse,hashlib,io,json,subprocess
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score,f1_score
from sklearn.neighbors import NearestCentroid
from sklearn.preprocessing import StandardScaler
import inference as inf

SOURCE="fe2e0d45f1057d112e051d309070992fc178e7f6922cc7b4e8b2bd310303a053"

def data(path):
    if path.stat().st_size>12_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=SOURCE:
        raise ValueError("ISOLET dataset ZIP checksum mismatch")
    with ZipFile(path) as z:
        parts=[subprocess.run(["gzip","-dc"],input=z.read(n),capture_output=True,check=True,timeout=15).stdout
               for n in ("isolet1+2+3+4.data.Z","isolet5.data.Z")]
    ds=[np.loadtxt(io.BytesIO(b),delimiter=",") for b in parts]
    if tuple(d.shape for d in ds)!=((6238,618),(1559,618)) or any(np.max(np.abs(d[:,:617]))>1.0001 for d in ds):
        raise ValueError("Unexpected ISOLET dimensions or feature encoding")
    return ds,hashlib.sha256(parts[1]).hexdigest()

def score(y,p):
    return {"correct":int((y==p).sum()),"accuracy":round(float(accuracy_score(y,p)),8),
            "macro_f1":round(float(f1_score(y,p,average="macro")),8)}

def put(p,d):
    p.write_text(json.dumps(d,sort_keys=True,allow_nan=False,indent=None if p.name in {"weights.json","holdout-examples.json"} else 2)+"\n")

def run(path,out):
    (tr,te),digest=data(path)
    x=tr[:,:617];y=tr[:,617].astype(int);xt=te[:,:617];yt=te[:,617].astype(int)
    # Published rows are speaker-ordered. A 156-row guard band exceeds any single speaker's 52 records.
    s=StandardScaler().fit(x[:4576]);aa=s.transform(x[:4576]);bb=s.transform(x[4732:])
    ranking=[]
    for C in (.025,.10,.40,1.6):
        m=LogisticRegression(C=C,max_iter=350,tol=1e-5).fit(aa,y[:4576])
        ranking.append((C,score(y[4732:],m.predict(bb))))
    c=max(ranking,key=lambda r:(r[1]["macro_f1"],-r[0]))[0]
    s=StandardScaler().fit(x);xx=s.transform(x);tt=s.transform(xt)
    m=LogisticRegression(C=c,max_iter=350,tol=1e-5).fit(xx,y)
    baseline=NearestCentroid().fit(xx,y).predict(tt)
    coef=m.coef_/s.scale_;offset=m.intercept_-coef@s.mean_
    final=m.predict(tt)
    params=np.c_[coef,offset].round(9).tolist()
    w=inf.weights(dict(schema="stackweft.letterform.linear.v1",labels=list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"),rows=params,attribution=inf.ATTR))
    reconstructed=(xt@np.array(params)[:,:617].T+np.array(params)[:,-1]).argmax(axis=1)+1
    if not np.array_equal(reconstructed,final):
        raise ValueError("JSON export altered a held-out label")
    examples=[]
    for i in np.linspace(0,len(te)-1,26,dtype=int):
        features=xt[i].tolist()
        examples.append({"input":features,"prediction":inf.predict(w,features),"observed":w["labels"][yt[i]-1]})
    out.mkdir(parents=True,exist_ok=True)
    put(out/"weights.json",w);put(out/"holdout-examples.json",examples)
    put(out/"example.json",examples[0]["input"]);put(out/"example-result.json",examples[0]["prediction"])
    put(out/"evaluation.json",dict(source_sha256=SOURCE,train=len(tr),validation=len(tr)-4732,
          held_out=len(te),held_out_split_sha256=digest,train_selection_records=4576,guard_band=156,
          validation_trials=ranking,selected_C=c,model=score(yt,final),centroid_baseline=score(yt,baseline)))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("data",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();run(a.data,a.output)
