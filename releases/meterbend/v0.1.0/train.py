"""Train MeterBend from pinned, real Numenta host CPU recordings."""
import argparse,datetime as dt,hashlib,json,math
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from meterbend import ATTR,SCHEMA,DATE,parse,vectors,score,load_weights,predict,causal_ranks,review_flags
REV="ea702d75cc2258d9d7dd35ca8e5e2539d71f3140"
PINS={"data/realAWSCloudwatch/ec2_cpu_utilization_24ae8d.csv":"ab446fbd8b9f37507eb2fdb06315826d8daeef02e241133ce06e0ee571ba53d9","data/realAWSCloudwatch/ec2_cpu_utilization_53ea38.csv":"8942e498de7b40f1b4a6d802755592c09b8fb73ce8f658763a09cb9ea1ea94ac","data/realAWSCloudwatch/ec2_cpu_utilization_5f5533.csv":"01613e6f632d067f11a5dfd40a188b0789752b388d9bc77a398bd06333878a76","data/realAWSCloudwatch/ec2_cpu_utilization_77c1ca.csv":"90ceabd570b449241ee24ff8a116a793979b7671ce4490707311bfea0e0aae1f","data/realAWSCloudwatch/ec2_cpu_utilization_825cc2.csv":"d768419037c9db269343822957314f57ee21a7d9a4d41df2add0d1ba45ba84de","data/realAWSCloudwatch/ec2_cpu_utilization_ac20cd.csv":"749a15c2e1a4543c21fee9cbf3338cd8a7ed5f5f8a1308b9b099b06c2c66e66b","data/realAWSCloudwatch/ec2_cpu_utilization_c6585a.csv":"d936cea74682ed43ac96b778352d7de294c0b0c168f4a7e6817162346cdb28c1","data/realAWSCloudwatch/ec2_cpu_utilization_fe7f93.csv":"f3433f8171f4dcea86c0c7af9996d0f166f812fa0f4567f1d5cd85d2d2cd69b4","labels/combined_windows.json":"1e1fbc4601321aad8d0f8b3784c8134299379f68f6c1f7777565f8ffd57ab6b1","LICENSE.txt":"0a0b4d0b10cb1f7ed9ab2993ef93defc03447e6eba9daca1315dd32dae4877e3"}
FILES=tuple(k for k in PINS if k.endswith(".csv"))
GROUPS=(FILES[:4],FILES[4:6],FILES[6:])
def sha(x):return hashlib.sha256(x).hexdigest()
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def labeltime(s):return dt.datetime.fromisoformat(s)
def prepare(g):
    for k,h in PINS.items():
        if sha(g[k])!=h:raise ValueError("source digest differs: "+k)
    labels=json.loads(g["labels/combined_windows.json"])
    out={}
    for k in FILES:
        windows=[[labeltime(p) for p in pair] for pair in labels[k[5:]]]
        samples=list(vectors(parse(g[k].decode("utf-8-sig"))))
        x=np.array([row[2] for row in samples])
        y=np.asarray([int(any(l<=t<=r for l,r in windows)) for t,v,f in samples])
        out[k]=(x,y,samples,windows)
    return out
def xy(out, paths):
    return np.concatenate([out[k][0] for k in paths]),np.concatenate([out[k][1] for k in paths])
def fit(x,y,c):
    m=x.mean(axis=0);s=x.std(axis=0);s[s<1e-8]=1
    a=LogisticRegression(C=c,class_weight="balanced",max_iter=800,tol=1e-7,random_state=13).fit((x-m)/s,y)
    return dict(schema=SCHEMA,attribution=ATTR,means=m.round(12).tolist(),scales=s.round(12).tolist(),
      coef=a.coef_[0].round(12).tolist(),bias=round(float(a.intercept_[0]),12),threshold=.5)
def predict_x(w,x):return np.array([score(w,f) for f in x])
def metrics(p,y):
    tp=int(np.sum(p&(y==1))); fp=int(np.sum(p&(y==0)));fn=int(np.sum((~p)&(y==1)))
    return dict(tp=tp,fp=fp,fn=fn,tn=len(y)-tp-fp-fn,rows=len(y),f1=round(2*tp/max(1,2*tp+fp+fn),8),
        precision=round(tp/max(1,tp+fp),8),recall=round(tp/max(1,tp+fn),8))
def select(scores,y,t):
    return max([(metrics(scores>=n,y)["f1"],float(n)) for n in t],key=lambda z:(z[0],z[1]))
def assessed(series,paths,calc,threshold):
    groups={}
    for k in paths:
        x,y,samples,windows=series[k]
        lookup={t:int(flag) for flag,(t,v,f) in zip(y,samples)}
        ranked=list(causal_ranks((t,v,calc(f)) for t,v,f in samples))
        vals=list(review_flags(ranked,threshold))
        yp=np.array([flag for t,v,r,flag in vals]);yt=np.array([lookup[t] for t,v,r,flag in vals])
        groups[k]=(yp,yt,[(t,v,[]) for t,v,r,flag in vals],windows)
    yps,yts=map(np.concatenate,zip(*[(p,y) for p,y,_,_ in groups.values()]))
    return metrics(yps,yts),groups
def windows_found(p,samples,windows):
    return sum(any(keep and l<=t<=r for keep,(t,_,_) in zip(p,samples)) for l,r in windows)
def main_run(g):
    series=prepare(g);train,valid,test=GROUPS
    x,y=xy(series,train);vx,vy=xy(series,valid);tx,ty=xy(series,test)
    grid=[]
    for c in (.03,.3,3):
        w=fit(x,y,c)
        for cut in (.85,.9,.95,.98):
            met,_=assessed(series,valid,lambda a:score(w,a),cut)
            grid.append((met["f1"],cut,c,w))
    f,t,c,w=max(grid,key=lambda q:(q[0],q[1],-q[2]))
    w["threshold"]=t
    base_f,base_t=max((assessed(series,valid,lambda a:a[0],cut)[0]["f1"],cut) for cut in (.85,.9,.95,.98))
    mm,mr=assessed(series,test,lambda a:score(w,a),t)
    bm,br=assessed(series,test,lambda a:a[0],base_t)
    detail=[]
    for k in test:
        mp,my,mt,win=mr[k];bp,by,bt,_=br[k]
        detail.append(dict(source=k,label_windows=len(win),model_windows_flagged=windows_found(mp,mt,win),
            baseline_windows_flagged=windows_found(bp,bt,win),model=metrics(mp,my),baseline=metrics(bp,by)))
    names=lambda group:[k.split("/")[-1] for k in group]
    ev=dict(schema="stackweft.meterbend.evaluation.v1",attribution=ATTR,data_revision=REV,source_sha256=PINS,
            splits=dict(train=dict(files=names(train),rows=len(y)),validation=dict(files=names(valid),rows=len(vy)),
             test=dict(files=names(test),rows=mm["rows"],sha256=sha(("".join(k+":"+t0.strftime(DATE)+"\n" for k in test for t0,v,f in mr[k][2])).encode()))),
            validation_model_f1=f,validation_baseline_f1=base_f,selected_C=c,model_threshold=w["threshold"],baseline_threshold=base_t,
            qualification_note="Initial global cutoff failed on these traces. Revision used causal ranks and alert spacing, with numeric settings selected on validation traces only. Revised results are retrospective and not a pristine first-use test.",
            test=dict(model=mm,baseline=bm,per_trace=detail))
    name=test[1]
    source=g[name].splitlines(keepends=True)
    snippet=b"".join(source[:81])
    example=predict(load_weights(w),parse(snippet.decode("utf-8-sig")))
    return {"weights.json":wire(w),"evaluation.json":wire(ev),"example.csv":snippet,
            "example-result.json":wire(example),"example-source.json":wire(dict(source=name,records=80,sha256=sha(snippet)))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();out=main_run({n:(a.source/n).read_bytes() for n in PINS})
    a.output.mkdir(exist_ok=True,parents=True)
    for k,v in out.items():(a.output/k).write_bytes(v)
    print(out["evaluation.json"].decode(),end="")
if __name__=="__main__":main()
