"""TraceSpindle: local auditable retrospective inference traces from numeric sensor snapshots."""
import argparse
from collections import Counter
import csv
from datetime import datetime
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MEMBERS=("datatraining.txt","datatest.txt","datatest2.txt")
FEATURES=("temperature_c","humidity_pct","light_lux","co2_ppm")
SCALE=((0.,60.),(0.,100.),(0.,200000.),(0.,10000.))

def sha(b):return hashlib.sha256(b).hexdigest()
def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def raw(p,bound):
    if p.stat().st_size>bound:raise ValueError("artifact exceeds byte bound")
    return p.read_bytes()
def parse(b):
    def unique(items):
        o={}
        for k,v in items:
            if k in o:raise ValueError("duplicate JSON key")
            o[k]=v
        return o
    return json.loads(b,object_pairs_hook=unique)
def vector(x):
    if not isinstance(x,(list,tuple)) or len(x)!=4 or any(type(v) not in (int,float) or not a<=v<=b for v,(a,b) in zip(x,SCALE)):
        raise ValueError("sensor shape/range mismatch")
    return tuple(float(v) for v in x)

def source(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        inputs={}
        for n in MEMBERS:
            members=[q for q in z.infolist() if q.filename.split("/")[-1]==n]
            if len(members)!=1 or members[0].file_size>3000000:
                raise ValueError("missing or excessive official dataset file")
            f=csv.reader(io.StringIO(z.read(members[0]).decode("utf-8-sig")),strict=True)
            h=next(f,None)
            if h is None or h[-6:]!=["Temperature","Humidity","Light","CO2","HumidityRatio","Occupancy"]:
                raise ValueError("unexpected official columns")
            rows=[];ts=set()
            for r in f:
                if not r: continue
                if len(r)<7:raise ValueError("incomplete official row")
                t=datetime.fromisoformat(r[-7])
                if t in ts:raise ValueError("duplicate source timestamps")
                y=int(r[-1])
                if y not in (0,1):raise ValueError("original category must be binary")
                rows.append((t,vector([float(v) for v in r[-6:-2]]),y));ts.add(t)
            if len(rows)<1000:raise ValueError("official source unexpectedly small")
            inputs[n]=sorted(rows)
    return inputs

def metrics(rows,rule):
    counts=[0,0];correct=[0,0]
    for _,x,y in rows:
        counts[y]+=1;correct[y]+=rule(x)==y
    if min(counts)<1:raise ValueError("both classes required for balanced comparison")
    return {"count":len(rows),"correct":sum(correct),"balanced_accuracy":round(statistics.fmean(correct[i]/counts[i] for i in (0,1)),10),
            "counts":counts,"hits_by_label":correct}

def light_fit(rows):
    labels=Counter(t[2] for t in rows);before=[0,0];best=(-1,0)
    by={}
    for _,x,y in rows:by.setdefault(x[2],[0,0])[y]+=1
    for level,c in sorted(by.items()):
        score=(before[0]/labels[0]+(labels[1]-before[1])/labels[1])/2
        best=max(best,(score,-level))
        before[0]+=c[0];before[1]+=c[1]
    return -best[1]

def fit(rows,penalty):
    mean=[statistics.fmean(r[1][i] for r in rows) for i in range(4)]
    sd=[max(.00001,statistics.pstdev(r[1][i] for r in rows)) for i in range(4)]
    X=[[(v-m)/s for v,m,s in zip(r[1],mean,sd)] for r in rows]; Y=[r[2] for r in rows]
    counts=Counter(Y);scale={i:len(Y)/(2*counts[i]) for i in (0,1)}
    c=[0.0]*5
    for step in range(140):
        g=[0.0]*5
        for v,y in zip(X,Y):
            a=max(-30,min(30,c[0]+sum(x*w for x,w in zip(v,c[1:]))))
            er=(1/(1+math.exp(-a))-y)*scale[y]
            g[0]+=er
            for i,q in enumerate(v,start=1):g[i]+=q*er
        for i,val in enumerate(g):
            c[i]-=.36*(val/len(Y)+(penalty*c[i] if i else 0))
    return {"mean":[round(x,11) for x in mean],"sd":[round(x,11) for x in sd],
            "coef":[round(x,11) for x in c]}
def valid(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","fit","light_threshold","fit_bounds"} or w["schema"]!="tracespindle.model.v1":
        raise ValueError("invalid model format")
    c=w["fit"]
    if not isinstance(c,dict) or set(c)!={"mean","sd","coef"}:
        raise ValueError("invalid model profile")
    for k,n in (("mean",4),("sd",4),("coef",5)):
        if not isinstance(c[k],list) or len(c[k])!=n or any(type(x) not in (int,float) or not -1e6<=x<=1e6 for x in c[k]):
            raise ValueError("invalid fit coefficient")
    if min(c["sd"])<=0 or type(w["light_threshold"]) not in (int,float) or not 0<=w["light_threshold"]<=200000:
        raise ValueError("invalid fit scale/light baseline")
    refs=w["fit_bounds"]
    if not isinstance(refs,list) or len(refs)!=4 or any(not isinstance(x,list) or len(x)!=2 or any(type(v) not in (int,float) or not -1e6<=v<=1e6 for v in x) or x[0]>x[1] for x in refs):
        raise ValueError("invalid fit support bounds")
    return w

def score(c,v):
    return c["coef"][0]+math.fsum((x-m)/s*w for x,m,s,w in zip(v,c["mean"],c["sd"],c["coef"][1:]))

def trace(ib,wb):
    w=valid(parse(wb));d=parse(ib)
    if not isinstance(d,list) or not 1<=len(d)<=10000:raise ValueError("expected up to ten thousand numeric snapshots")
    spans=[];mod=Counter();warnings=Counter();previous=None
    for row in d:
        if not isinstance(row,dict) or set(row)!={"offset_seconds",*FEATURES} or type(row["offset_seconds"])!=int or not 0<=row["offset_seconds"]<=2678400:
            raise ValueError("row contract or relative timing invalid")
        t=row["offset_seconds"];v=vector([row[k] for k in FEATURES])
        if previous is not None and t<=previous:raise ValueError("relative offsets must be strictly increasing")
        gap=previous is not None and t-previous>120;previous=t
        outside=[k for k,x,(a,b) in zip(FEATURES,v,w["fit_bounds"]) if not a<=x<=b]
        q=score(w["fit"],v);m=int(q>=0);l=int(v[2]>=w["light_threshold"])
        agree=m==l;notes=[]
        if gap:notes.append("long_input_gap")
        if outside:notes.append("outside_fit_feature_range")
        if not agree:notes.append("classifier_reference_disagreement")
        if abs(q)<.25:notes.append("small_model_margin")
        warnings.update(notes);mod[m]+=1
        spans.append({"offset_seconds":t,"model_class":m,"light_reference_class":l,"model_margin":round(q,6),
                      "out_of_fit_features":outside,"review_flags":notes})
    return {"schema":"tracespindle.trace.v1","attribution":OWNER,"input_sha256":sha(ib),"weights_sha256":sha(wb),
        "stages":[{"name":"numeric_validation","reads":len(d)},
                  {"name":"inference_and_reference","model_class_counts":dict(sorted((str(k),v) for k,v in mod.items()))},
                  {"name":"offline_review","condition_counts":dict(sorted(warnings.items()))}],
        "events":spans}

def audit(ib,wb,rb):
    r=trace(ib,wb)
    if r!=parse(rb):raise ValueError("trace receipt mismatches exact replay")
    return {"schema":"tracespindle.verify.v1","attribution":OWNER,"trace_sha256":sha(rb),
            "input_sha256":r["input_sha256"],"weights_sha256":r["weights_sha256"],
            "events":len(r["events"]),"verified":"exact_semantic_replay"}

def train(blob,out):
    d=source(blob);train=d[MEMBERS[0]]
    days=sorted({r[0].date() for r in train});split=days[-2]
    tr=[r for r in train if r[0].date()<split];dev=[r for r in train if r[0].date()>=split]
    light=light_fit(tr);cands=[(p,fit(tr,p)) for p in (0.001,0.02,0.1)]
    p,m=max(cands,key=lambda r:(metrics(dev,lambda x:int(score(r[1],x)>=0))["balanced_accuracy"],-r[0]))
    w=valid({"schema":"tracespindle.model.v1","attribution":OWNER,"fit":m,"light_threshold":light,
             "fit_bounds":[[min(r[1][i] for r in tr),max(r[1][i] for r in tr)] for i in range(4)]})
    wb=dump(w).encode();tr_seen={r[1] for r in train};train_times={r[0] for r in train}
    e={"attribution":OWNER,"source_sha256":sha(blob),"first_development_day":split.isoformat(),
       "fit_count":len(tr),"development_count":len(dev),"selected_penalty":p,"test":{}}
    majority=Counter(r[2] for r in tr).most_common(1)[0][0]
    example=None
    for name in MEMBERS[1:]:
        rr=[r for r in d[name] if r[1] not in tr_seen and r[0] not in train_times]
        e["test"][name]={"source_count":len(d[name]),"excluded_overlap":len(d[name])-len(rr),
                         "heldout_sha256":sha(dump([[t.isoformat(),x,y] for t,x,y in rr]).encode()),
                         "model":metrics(rr,lambda x:int(score(m,x)>=0)),
                         "light":metrics(rr,lambda x:int(x[2]>=light)),
                         "majority":metrics(rr,lambda x:majority)}
        if example is None:
            q=rr[:24];t0=q[0][0]
            example=[{"offset_seconds":int((t-t0).total_seconds()),**dict(zip(FEATURES,x))} for t,x,y in q]
    ib=dump(example).encode();rb=dump(trace(ib,wb)).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,b in (("weights.json",wb),("evaluation.json",dump(e).encode()),("example.json",ib),
                ("example-trace.json",rb),("example-audit.json",dump(audit(ib,wb,rb)).encode())):
        (out/f).write_bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for c in ("trace","audit"):
        a=s.add_parser(c);a.add_argument("input",type=Path);a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if c=="audit":a.add_argument("trace_file",type=Path)
    a=s.add_parser("train");a.add_argument("archive",type=Path);a.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(raw(a.archive,12_000_000),a.output);return 0
        ib=raw(a.input,4_000_000);wb=raw(a.weights,100000)
        q=trace(ib,wb) if a.cmd=="trace" else audit(ib,wb,raw(a.trace_file,9_000_000))
        print(dump(q),end="");return 0
    except (ValueError,TypeError,KeyError,OSError,csv.Error,zipfile.BadZipFile) as e:
        print(f"tracespindle: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
