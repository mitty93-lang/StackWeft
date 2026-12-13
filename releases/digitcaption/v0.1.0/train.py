"""Train DigitCaption from the pinned Free Spoken Digit Dataset ZIP."""
import argparse,base64,hashlib,io,json,re,sys
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from sklearn.linear_model import LogisticRegression
from digitcaption import features,ATTR,SCHEMA,CLASSES,parse_weights,predict
SOURCE_SHA="beaca4fb849cad13103b2cffba913b3d7fdb5f15222da4ddd07187b3c38a757a"
SOURCE_REV="26eb9aaf76e81b692f806f9140c2d2777410d7a1"
TRAIN=("george","jackson","lucas","nicolas")
VALID=("theo",)
TEST=("yweweler",)
H=(.03,.1,.3,1,3,10)
RX=re.compile(r"/recordings/([0-9])_([a-z]+)_([0-9]+)\.wav$")
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(v):return (json.dumps(v,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()
def fit(x,y,c):
    mean=x.mean(axis=0);scale=x.std(axis=0)
    scale[scale==0]=1
    m=LogisticRegression(C=c,max_iter=1500,tol=1e-5,random_state=77).fit((x-mean)/scale,y)
    return dict(schema=SCHEMA,attribution=ATTR,class_ids=CLASSES,mean=mean.round(12).tolist(),scales=scale.round(12).tolist(),
            coef=m.coef_.round(12).tolist(),bias=m.intercept_.round(12).tolist())
def collect(data):
    if sha(data)!=SOURCE_SHA:raise ValueError("FSDD archive hash mismatch")
    paths=set(); samples=[]
    with ZipFile(io.BytesIO(data)) as z:
        for name in sorted(z.namelist()):
            m=RX.search(name)
            if not m:continue
            lab,speaker,ix=m.groups()
            k=(int(lab),speaker,int(ix))
            if k in paths:raise ValueError("duplicate recording")
            paths.add(k)
            raw=z.read(name)
            samples.append((name,k,raw,features(raw)))
    if len(samples)!=3000 or {x[1][1] for x in samples}!=set(TRAIN+VALID+TEST):
        raise ValueError("unexpected data inventory")
    dig=[sha(x[2]) for x in samples]
    if len(set(dig))!=len(dig): raise ValueError("byte-identical files detected")
    return samples
def parts(samples,speakers):return [r for r in samples if r[1][1] in speakers]
def xy(rows):return np.array([r[3] for r in rows]),np.array([r[1][0] for r in rows])
def classify(w,x):
    state=parse_weights(w)
    return np.array([int(predict(state,v)["text"]) for v in x])
def accuracy(p,y):return int(np.sum(p==y))
def main_run(data):
    samples=collect(data)
    train,valid,test=[parts(samples,s) for s in (TRAIN,VALID,TEST)]
    x,y=xy(train); xv,yv=xy(valid); xt,yt=xy(test)
    grid=[(c,accuracy(classify(fit(x,y,c),xv),yv)) for c in H]
    chosen=min(grid,key=lambda e:(-e[1],e[0]))[0]
    xf,yf=xy(train+valid); w=fit(xf,yf,chosen)
    pred=classify(w,xt)
    mean,scale,_,_=parse_weights(w)
    centers=np.array([((xf[yf==k]-mean)/scale).mean(axis=0) for k in CLASSES])
    near=(((((xt-mean)/scale)[:,None,:]-centers[None,:,:])**2).sum(axis=2)).argmin(axis=1)
    confusion=np.zeros((10,10),dtype=int)
    for a,b in zip(yt,pred):confusion[a,b]+=1
    ev=dict(schema="stackweft.digitcaption.evaluation.v1",attribution=ATTR,source_revision=SOURCE_REV,
            source_archive_sha256=SOURCE_SHA,source_audio_files=len(samples),
            split=dict(train=dict(speakers=TRAIN,rows=len(train)),validation=dict(speakers=VALID,rows=len(valid)),
              test=dict(speakers=TEST,rows=len(test),sha256=sha(("".join(r[0]+"\n" for r in test)).encode()))),
            validation_accuracy_counts=grid,selected_C=chosen,
            test=dict(correct=accuracy(pred,yt),total=len(yt),centroid_correct=accuracy(near,yt),
                       majority_correct=int(np.sum(yt==0)),confusion=confusion.tolist()),
            note="Held-out speaker is absent from training and tuning; no augmentation or synthetic audio.")
    name,group,raw,f=test[0]
    return {"weights.json":wire(w),"evaluation.json":wire(ev),"example.wav":raw,
            "example-result.json":wire(predict(parse_weights(w),f)),
            "example-source.json":wire(dict(source=name,sha256=sha(raw),recorded_digit=group[0],source_license="CC-BY-SA-4.0"))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("archive",type=Path);p.add_argument("out",type=Path)
    args=p.parse_args()
    results=main_run(args.archive.read_bytes())
    args.out.mkdir(exist_ok=True,parents=True)
    for k,v in results.items():(args.out/k).write_bytes(v)
    print(results["evaluation.json"].decode(),end="")
if __name__=="__main__":main()
