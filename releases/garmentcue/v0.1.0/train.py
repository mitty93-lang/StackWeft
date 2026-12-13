"""Train the complete GarmentCue weights from pinned Fashion-MNIST files."""
import argparse,gzip,hashlib,io,json,struct
from pathlib import Path
import numpy as np
from PIL import Image
from garmentcue import ATTR,S,NAMES,features,weights,prediction
REV="b2617bb6d3ffa2e429640350f613e3291e10b141"
PINS={"train-images-idx3-ubyte.gz":"3aede38d61863908ad78613f6a32ed271626dd12800ba2636569512369268a84","train-labels-idx1-ubyte.gz":"a04f17134ac03560a47e3764e11b92fc97de4d1bfaf8ba1a3aa29af54cc90845","t10k-images-idx3-ubyte.gz":"346e55b948d973a97e58d2351dde16a484bd415d4595297633bb08f03db6a073","t10k-labels-idx1-ubyte.gz":"67da17c76eaffca5446c3361aaab5c3cd6d1c2608764d35dfb1850b086bf8dd5"}
NAMES_DATA=tuple(PINS)
H=(10,100,400,1200)
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return (json.dumps(x,separators=(",",":"),sort_keys=True,allow_nan=False)+"\n").encode()
def idx(name,z):
    if sha(z)!=PINS[name]:raise ValueError("source hash differs: "+name)
    b=gzip.decompress(z)
    if "images" in name:
        m,n,r,c=struct.unpack(">4I",b[:16]); size=60000 if name.startswith("train") else 10000
        if (m,n,r,c)!=(2051,size,28,28) or len(b)!=16+n*r*c:raise ValueError("invalid images")
        return np.frombuffer(b[16:],np.uint8).reshape(n,r,c)
    m,n=struct.unpack(">2I",b[:8]); size=60000 if name.startswith("train") else 10000
    if (m,n)!=(2049,size) or len(b)!=8+n:raise ValueError("invalid labels")
    labels=np.frombuffer(b[8:],np.uint8)
    if not (labels<10).all():raise ValueError("unexpected label")
    return labels
def extract(a):
    return np.concatenate([features(a[i:i+512]) for i in range(0,len(a),512)])
def prep(x,y):
    m=x.mean(axis=0);s=x.std(axis=0);s[s<1e-8]=1
    z=(x-m)/s
    one=np.eye(10)[y]
    p=one.mean(axis=0)
    return m,s,z.T@z,z.T@(one-p),p
def fit(pre,c):
    m,s,gram,cross,p=pre
    coef=np.linalg.solve(gram+c*np.eye(len(m)),cross)
    rnd=lambda a:a.round(9).tolist()
    return dict(schema=S,attribution=ATTR,classes=NAMES,means=rnd(m),scales=rnd(s),coef=rnd(coef),bias=rnd(p))
def classify(w,x):
    m,s,W,b=weights(w);return (((x-m)/s)@W+b).argmax(axis=1)
def main_run(g):
    raw=[idx(n,g[n]) for n in NAMES_DATA]
    xx,y,xtr,yt=raw
    xf=extract(xx);xt=extract(xtr)
    perm=np.random.default_rng(1235).permutation(len(y)); ti=perm[:55000];vi=perm[55000:]
    p=prep(xf[ti],y[ti])
    results=[[c,int((classify(fit(p,c),xf[vi])==y[vi]).sum())] for c in H]
    chosen=min(results,key=lambda e:(-e[1],e[0]))[0]
    ws=fit(prep(xf,y),chosen);yp=classify(ws,xt)
    m,s,*_=weights(ws); train=(xf-m)/s; test=(xt-m)/s
    means=np.array([train[y==i].mean(axis=0) for i in range(10)])
    center=((test@means.T)*2-(means**2).sum(axis=1)).argmax(axis=1)
    confusion=np.zeros((10,10),dtype=int);np.add.at(confusion,(yt,yp),1)
    ev=dict(source_revision=REV,source_sha256=PINS,attribution=ATTR,
        evaluation=dict(validations=results,selected_regularization=chosen,fit_rows=55000,validation_rows=5000,final_train_rows=60000,held_out_rows=10000,
          correct=int((yp==yt).sum()),baseline_correct=int((center==yt).sum()),majority_correct=1000,confusion=confusion.tolist(),
          split_sha256=sha(np.arange(len(yt),dtype="<i8").tobytes())),
        note="Official test split from Zalando. Validation selected regularization using training rows only.")
    ex=xtr[0];b=io.BytesIO()
    Image.fromarray(ex).save(b,format="PNG",compress_level=9)
    return {"weights.json":wire(ws),"evaluation.json":wire(ev),"example.png":b.getvalue(),"example-result.json":wire(prediction(weights(ws),ex[None,:])[0]),
        "example-source.json":wire(dict(index=0,label=NAMES[int(yt[0])],archive="t10k-images-idx3-ubyte.gz",transform="Lossless PNG export."))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    out=main_run({n:(a.source/n).read_bytes() for n in NAMES_DATA})
    a.out.mkdir(parents=True,exist_ok=True)
    for k,b in out.items():(a.out/k).write_bytes(b)
    print(out["evaluation.json"].decode(),end="")
if __name__=="__main__": main()
