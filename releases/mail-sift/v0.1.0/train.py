# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Reproduce MailSift from the pinned UCI Spambase artifact."""
import argparse, csv, hashlib, json
from pathlib import Path
from zipfile import ZipFile
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, f1_score
from sklearn.preprocessing import StandardScaler
from inference import ATTR, classify, log_features

SOURCE="813ac1df8effac70463c09c9c4b11e8803eefcab54771af66150852bcdcd1636"
def sha(b): return hashlib.sha256(b).hexdigest()
def dump(path,obj):
    path.write_text(json.dumps(obj,sort_keys=True,separators=(",",":"))+"\n",encoding="utf-8")

def train(source,out):
    if sha(source.read_bytes()) != SOURCE: raise ValueError("wrong original dataset digest")
    with ZipFile(source) as z:
        raw=z.read("spambase.data")
    grouped={}
    for row in csv.reader(raw.decode("ascii").splitlines()):
        features=tuple(float(n) for n in row[:-1])
        y=int(row[-1])
        if len(features)!=57 or y not in (0,1): raise ValueError("invalid source record")
        grouped.setdefault(features,set()).add(y)
    sets=[[],[],[]]
    groups=[(sha(json.dumps(x,separators=(",",":")).encode()),x,next(iter(y))) for x,y in grouped.items() if len(y)==1]
    for label in (0,1):
        rows=sorted(r for r in groups if r[-1]==label)
        a,b=int(len(rows)*.65),int(len(rows)*.8)
        for s, part in zip(sets,(rows[:a],rows[a:b],rows[b:])): s.extend(part)
    matrices=[np.array([log_features(list(r[1])) for r in ss]) for ss in sets]
    yr=[np.array([r[2] for r in ss]) for ss in sets]
    scaler=StandardScaler().fit(matrices[0])
    xt,xv,xe=[scaler.transform(q) for q in matrices]
    def fit(c): return LogisticRegression(C=c,solver="liblinear",max_iter=1000,random_state=0).fit(xt,yr[0])
    # Tune the margin only on validation, then touch the frozen test exactly once.
    initial=fit(.1)
    initial_val=float(f1_score(yr[1],initial.predict(xv)))
    options=[]
    for c in (.01,.1,1.,10.):
        lr=fit(c)
        val=lr.predict_proba(xv)[:,1]
        for t in (.35,.4,.45,.5,.55,.6,.65):
            options.append((float(f1_score(yr[1],val>=t)), -abs(t-.5), -c, t, lr))
    fv,_,nc,t,lr=max(options,key=lambda v:v[:4])
    def clean(values):return [round(float(x),12) for x in values]
    w=dict(schema=1,transform="log1p",center=clean(scaler.mean_),scale=clean(scaler.scale_),
           coefficients=clean(lr.coef_[0]),intercept=round(float(lr.intercept_[0]),12),
           threshold=t, attribution=ATTR)
    scores=np.array([classify(list(r[1]),w)["spam_score"] for r in sets[2]])
    initial_scores=initial.predict_proba(xe)[:,1]
    p=scores>=t; y=yr[2]
    metrics=dict(attribution=ATTR,dataset_archive_sha256=SOURCE,dataset_member_sha256=sha(raw),
       duplicate_rows_removed=4601-len(grouped),conflicting_feature_groups_removed=len(grouped)-len(groups),
       splits=[{"rows":len(ss), "spam":int(yy.sum()),"sha256":sha(("".join(r[0]+str(r[2])+"\n" for r in ss)).encode())} for ss,yy in zip(sets,yr)],
       selected_c=-nc,threshold=t,initial_validation_f1=initial_val,validation_f1=fv,
       test_f1=float(f1_score(y,p)),test_average_precision=float(average_precision_score(y,scores)),
       default_margin_test_f1=float(f1_score(y,initial_scores>=.5)),
       majority_test_accuracy=float((y==0).mean()),
       test_accuracy=float((y==p).mean()),tn=int(((y==0)&~p).sum()),fp=int(((y==0)&p).sum()),
       fn=int(((y==1)&~p).sum()),tp=int(((y==1)&p).sum()))
    out.mkdir(parents=True,exist_ok=True)
    example=list(sets[2][0][1]);dump(out/"example.json",example);dump(out/"example-result.json",classify(example,w))
    dump(out/"weights.json",w);dump(out/"evaluation.json",metrics)
    print(json.dumps(metrics,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args();train(a.archive,a.output)
