"""Deterministic training and frozen evaluation for HTRU2. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import platform
from zipfile import ZipFile

from inference import CREDIT, FEATURES, SCALE, SCHEMA, infer, integer_score, validate

SOURCE = "https://archive.ics.uci.edu/static/public/372/htru2.zip"
ARCHIVE_SHA = "ba442c076dd22a8952700f26e38499fc1806037dcf7bea0e125e6bfba393f379"
CSV_SHA = "b13b4d8929e96ecd196e464c1c8a454c3ac2ffa631015f6388957531a9923f59"
MODEL = "pulsar-candidate-ranker-v0.1.0"
NAMES = ("train","validation","test")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def dump(p,obj):
    p.write_text(json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def load(path):
    if not path.is_file():
        raise ValueError("expected the pinned UCI ZIP")
    with path.open("rb") as f:
        raw=f.read(4*1024*1024+1)
    if sha(raw)!=ARCHIVE_SHA:
        raise ValueError("HTRU2 archive digest mismatch")
    with ZipFile(io.BytesIO(raw)) as z:
        payload=z.read("HTRU_2.csv")
    if sha(payload)!=CSV_SHA:
        raise ValueError("HTRU2 CSV digest mismatch")
    values={}
    source_records=0
    for row in csv.reader(io.StringIO(payload.decode("ascii"),newline="")):
        source_records+=1
        if len(row)!=9 or row[8] not in {"0","1"}:
            raise ValueError("invalid source row")
        x=tuple(float(v) for v in row[:8])
        if any(not -1e6<=v<=1e6 for v in x):
            raise ValueError("invalid source feature")
        values.setdefault(x,set()).add(int(row[8]))
    conflicting=sum(len(ys)>1 for ys in values.values())
    records=[(x,next(iter(ys))) for x,ys in sorted(values.items()) if len(ys)==1]
    return records,{"source_records":source_records,"unique_usable":len(records),"conflicting_feature_groups":conflicting}


def key(x):
    return ",".join(v.hex() for v in x)


def split(rows):
    subsets={k:[] for k in NAMES}
    for x,y in rows:
        h=int(sha(("htru2-stackweft-v1:"+key(x)).encode())[:8],16)%10
        subsets[NAMES[0 if h<6 else 1 if h<8 else 2]].append((x,y))
    return subsets


def fingerprint(rows):
    return sha("".join(f"{key(x)}:{y}\n" for x,y in rows).encode())


def fit(train):
    edges=[]
    ratios=[]
    pos=sum(y for _,y in train); neg=len(train)-pos
    for n in range(8):
        column=sorted(x[n] for x,_ in train)
        cuts=[column[len(column)*i//16] for i in range(1,16)]
        counts=[[1]*16,[1]*16]
        for x,y in train:
            counts[y][bisect_right(cuts,x[n])]+=1
        ratios.append([math.log((b/(pos+16))/(a/(neg+16))) for a,b in zip(*counts)])
        edges.append(cuts)
    return edges,ratios,math.log(pos/neg)


def discriminative(train, edges):
    # Fit weights jointly so correlated profile moments do not multiply evidence.
    features=[([16*j+bisect_right(cuts,v) for j,(v,cuts) in enumerate(zip(x,edges))],y) for x,y in train]
    # Aggregate identical feature-bin patterns without changing the full-batch objective.
    grouped={}
    for ids,y in features:
        key=tuple(ids)
        count,positive=grouped.get(key,(0,0))
        grouped[key]=count+1,positive+y
    weights=[0.0]*128
    bias=math.log(sum(y for _,y in train)/sum(1-y for _,y in train))
    for epoch in range(180):
        grad=[0.0]*128
        bg=0.0
        for indices,(total,positive) in grouped.items():
            z=bias+sum(weights[i] for i in indices)
            err=total/(1+math.exp(-max(-60,min(60,z))))-positive
            bg+=err
            for i in indices:
                grad[i]+=err
        rate=3.0/(1+epoch/120)
        for i in range(128):
            weights[i]-=rate*(grad[i]/len(train)+0.0005*weights[i])
        bias-=rate*bg/len(train)
    return [weights[i:i+16] for i in range(0,128,16)],bias


def float_score(edges,ratios,bias,features):
    return bias+sum(row[bisect_right(cuts,v)] for v,cuts,row in zip(features,edges,ratios))


def metrics(scores,labels,cutoff):
    counts=Counter((int(s>=cutoff),y) for s,y in zip(scores,labels))
    tp=counts[1,1];fp=counts[1,0];fn=counts[0,1];tn=counts[0,0]
    return dict(records=len(labels),tp=tp,fp=fp,fn=fn,tn=tn,correct=tp+tn,
                f1=round(2*tp/(2*tp+fp+fn),8) if 2*tp+fp+fn else 0.0,
                recall=round(tp/(tp+fn),8) if tp+fn else 0.0,
                precision=round(tp/(tp+fp),8) if tp+fp else 0.0)


def threshold(scores, labels):
    totals=Counter()
    hits=Counter()
    for s,y in zip(scores,labels):
        totals[s]+=1;hits[s]+=y
    pos=sum(labels);tp=predicted=0
    best=max(scores)+1; numerator=0; denominator=1
    for s in sorted(totals,reverse=True):
        tp+=hits[s];predicted+=totals[s]
        if tp*denominator > numerator*(predicted+pos):
            best=s;numerator=tp;denominator=predicted+pos
    return best


def benchmark(archive,out,validation_only=False):
    rows,summary=load(archive)
    subsets=split(rows)
    partitions=[{key(x) for x,_ in subsets[k]} for k in NAMES]
    if any(partitions[i]&partitions[j] for i,j in ((0,1),(0,2),(1,2))):
        raise ValueError("split overlap")
    train, v, test=[subsets[k] for k in NAMES]
    edges,nb_weights,nb_bias=fit(train)
    labels=[y for _,y in v]
    nb_scores=[float_score(edges,nb_weights,nb_bias,x) for x,_ in v]
    nb_threshold=threshold(nb_scores,labels)
    logistic_weights,logistic_bias=discriminative(train,edges)
    log_scores=[float_score(edges,logistic_weights,logistic_bias,x) for x,_ in v]
    log_threshold=threshold(log_scores,labels)
    initial=metrics(nb_scores,labels,nb_threshold)
    revised=metrics(log_scores,labels,log_threshold)
    use_logistic=revised["f1"]>=initial["f1"]
    ratios,bias=(logistic_weights,logistic_bias) if use_logistic else (nb_weights,nb_bias)
    m={"schema":SCHEMA,"attribution":CREDIT,"features":FEATURES,"scale":SCALE,"edges":edges,
       "weights":[[round(w*SCALE) for w in row] for row in ratios],"bias":round(bias*SCALE),"threshold":0}
    f=lambda x:float_score(edges,ratios,bias,x)
    q=lambda x:integer_score(m,x)
    b=lambda x:x[2]
    labels=[y for _,y in v]
    fs,qs,bs=[[fn(x) for x,_ in v] for fn in (f,q,b)]
    fc,bc=threshold(fs,labels),threshold(bs,labels)
    qc=math.ceil(fc*SCALE)
    # If rounding loses validation F1, allow a validation-only threshold adjustment.
    if metrics(qs,labels,qc)["f1"]<metrics(fs,labels,fc)["f1"]:
        qc=threshold(qs,labels)
    m["threshold"]=qc
    validate(m)
    observed={"histogram_nb_calibrated":initial,"histogram_logistic_calibrated":revised,"float_default":metrics(fs,labels,0), "float_calibrated":metrics(fs,labels,fc),
              "single_feature":metrics(bs,labels,bc), "int16":metrics(qs,labels,qc),
              "float_int16_agreement":sum((s>=fc)==(t>=qc) for s,t in zip(fs,qs))}
    r=dict(attribution=CREDIT,model=MODEL,dataset=dict(summary,source=SOURCE,license="CC BY 4.0",
           archive_sha256=ARCHIVE_SHA,csv_sha256=CSV_SHA),splits={k:dict(records=len(subsets[k]),
           positive=sum(y for _,y in subsets[k]),sha256=fingerprint(subsets[k])) for k in NAMES},
           validation=observed,selected_architecture="histogram_logistic" if use_logistic else "histogram_nb",thresholds=dict(float_log_odds=fc,int16=qc,profile_excess_kurtosis=bc),
           raw_coefficient_bytes={"binary64":1032,"int16":258},python=platform.python_version())
    if validation_only:
        return r
    r["measured"]={}
    for name, part in (("train",train),("held_out",test)):
        labels=[y for _,y in part]
        r["measured"][name]={k:metrics([fn(x) for x,_ in part],labels,cut)
                             for k,fn,cut in (("int16",q,qc),("float",f,fc),("single_feature",b,bc),
                                              ("majority",lambda x:0,1))}
    out.mkdir(parents=True,exist_ok=True)
    # Real holdout example: first positive by sorted numeric feature tuple.
    x=next(x for x,y in test if y)
    dump(out/"weights.json",m)
    dump(out/"example.json",x)
    dump(out/"example-result.json",infer(m,list(x)))
    dump(out/"evaluation.json",r)
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive",type=Path)
    p.add_argument("--output",type=Path,default=Path("verified-run"))
    p.add_argument("--validation-only",action="store_true")
    a=p.parse_args()
    result=benchmark(a.archive,a.output,a.validation_only)
    print(json.dumps(result,indent=2))
