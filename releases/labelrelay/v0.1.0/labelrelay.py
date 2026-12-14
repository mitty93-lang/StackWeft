"""LabelRelay: offline digit suggestions and human annotation handoff."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

AUTHOR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DOI = "https://archive.ics.uci.edu/dataset/81/pen%2Bbased%2Brecognition%2Bof%2Bhandwritten%2Bdigits"
RUN = Path(__file__).resolve().parent / "verified-run"
CLASSES = tuple(range(10))
MODES = ("one", "four", "eight")

def encode(x):
    return json.dumps(x, indent=2, sort_keys=True, allow_nan=False)+"\n"

def sha(b):
    return hashlib.sha256(b).hexdigest()

def identity(x):
    return sha(encode(x).encode())

def read(path):
    if path.stat().st_size > 8_000_000:
        raise ValueError("JSON too large")
    return json.loads(path.read_text(encoding="utf-8"))

def output(path,x):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(encode(x))

def valid_values(a):
    if not isinstance(a,(tuple,list)) or len(a)!=16 or any(type(v) is not int or not 0<=v<=100 for v in a):
        raise ValueError("expected 16 integer pen coordinates in [0,100]")
    return tuple(a)

def parse(raw):
    rows=[]
    for line in csv.reader(io.StringIO(raw.decode("ascii"))):
        if len(line)!=17:
            raise ValueError("wrong UCI column count")
        a=tuple(int(x) for x in line)
        if a[-1] not in CLASSES:
            raise ValueError("wrong UCI digit class")
        rows.append((valid_values(a[:-1]),a[-1]))
    return rows

def data(path):
    raw=path.read_bytes()
    if len(raw)>10_000_000:
        raise ValueError("archive too large")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        found={}
        for name in ("pendigits.tra","pendigits.tes"):
            matched=[i for i in z.infolist() if i.filename.rsplit("/",1)[-1]==name]
            if len(matched)!=1 or matched[0].file_size>3_000_000:
                raise ValueError("missing or ambiguous UCI member")
            b=z.read(matched[0]); found[name]=(sha(b),parse(b))
    return sha(raw),found

def unique(rows):
    labels=defaultdict(set)
    for x,y in rows:
        labels[x].add(y)
    return [(x,next(iter(ys))) for x,ys in sorted(labels.items()) if len(ys)==1]

def dist(x,y):
    return sum((a-b)**2 for a,b in zip(x,y))

def centroids(rows,k):
    fitted={}
    for label in CLASSES:
        rs=[x for x,y in rows if y==label]
        if len(rs)<k:
            raise ValueError("insufficient distinct rows per digit")
        means=[tuple(statistics.mean(col) for col in zip(*rs))]
        if k>1:
            means=[min(rs,key=lambda x:dist(x,means[0]))]
            while len(means)<k:
                means.append(max(rs,key=lambda x:min(dist(x,p) for p in means)))
            for _ in range(7):
                buckets=[[] for _ in means]
                for x in rs:
                    j=min(range(len(means)),key=lambda i:dist(x,means[i]))
                    buckets[j].append(x)
                means=[tuple(statistics.mean(col) for col in zip(*b)) if b else p for p,b in zip(means,buckets)]
        fitted[str(label)]=[[round(v,8) for v in p] for p in means]
    return fitted

def score(row,model):
    ranks=sorted((min(dist(row,p) for p in model[str(y)]),y) for y in CLASSES)
    d,y=ranks[0];d2,_=ranks[1]
    return y,round((d2-d)/max(d2,1),8),[j for _,j in ranks[:3]]

def result(arr,model,t):
    table=Counter(); covered_n=correct=top3=covered_correct=0
    for x,y in arr:
        p,m,k=score(x,model); table[(y,p)]+=1
        correct+=p==y;top3+=y in k;covered_n+=m>=t;covered_correct+=(m>=t and p==y)
    return {"rows":len(arr),"top1":correct,"top3":top3,"review_margin_threshold":t,
            "high_margin":covered_n,"high_margin_correct":covered_correct,
            "confusion":[[table[(i,j)] for j in CLASSES] for i in CLASSES]}

def load_weights(path):
    raw=path.read_bytes()
    w=json.loads(raw)
    if (not isinstance(w,dict) or w.get("schema")!="labelrelay.weights.v1" or w.get("attribution")!=AUTHOR
      or w.get("selected") not in MODES or type(w.get("threshold")) not in (float,int) or not 0<=w["threshold"]<=1):
        raise ValueError("invalid weights metadata")
    allm=w["models"]
    if set(allm)!=set(MODES):
        raise ValueError("invalid model sets")
    for key,k in zip(MODES,(1,4,8)):
        if set(allm[key])!={str(y) for y in CLASSES}:
            raise ValueError("invalid labels")
        for ps in allm[key].values():
            if len(ps)!=k or any(len(p)!=16 or any(type(v) not in (float,int) or not 0<=v<=100 for v in p) for p in ps):
                raise ValueError("invalid fitted prototype")
    return w,sha(raw)

def queue(x,w,wh):
    if not isinstance(x,dict) or set(x)!={"schema","items"} or x["schema"]!="labelrelay.cases.v1" or not isinstance(x["items"],list) or not 1<=len(x["items"])<=10000:
        raise ValueError("invalid input batch")
    seen=set(); out=[]
    for row in x["items"]:
        if not isinstance(row,dict) or set(row)!={"id","coordinates"}:
            raise ValueError("unexpected case field")
        ident=row["id"]
        if not isinstance(ident,str) or not 1<=len(ident)<=160 or any(ord(v)<32 for v in ident) or ident in seen:
            raise ValueError("invalid/duplicate case ID")
        seen.add(ident)
        vals=valid_values(row["coordinates"])
        y,m,k=score(vals,w["models"][w["selected"]])
        out.append({"id":ident,"suggested_digit":y,"alternatives":k,"margin":m,
                    "priority":"review-first" if m<w["threshold"] else "standard-review"})
    out.sort(key=lambda r:(r["margin"],r["id"]))
    return {"schema":"labelrelay.queue.v1","weights_sha256":wh,"cases_sha256":identity(x),
            "analysis_only":True,"queue_id":identity([wh,x]),"items":out}

def finalize(payload,w,wh,existing,decisions):
    good=queue(payload,w,wh)
    if encode(good)!=encode(existing):
        raise ValueError("queue/content replay mismatch")
    if not isinstance(decisions,dict) or set(decisions)!={"schema","queue_id","items"} or decisions["schema"]!="labelrelay.decisions.v1" or decisions["queue_id"]!=good["queue_id"] or not isinstance(decisions["items"],list):
        raise ValueError("decisions not linked to queue")
    known={r["id"]:r for r in good["items"]}; out={}
    for r in decisions["items"]:
        if not isinstance(r,dict) or set(r)!={"id","digit"} or r["id"] not in known or r["id"] in out or type(r["digit"]) is not int or r["digit"] not in CLASSES:
            raise ValueError("unknown or duplicate decision ID, or invalid digit")
        out[r["id"]]=r["digit"]
    return {"schema":"labelrelay.label-receipt.v1","queue_id":good["queue_id"],
        "weights_sha256":wh,"cases_sha256":good["cases_sha256"],"decisions_sha256":identity(decisions),
        "labels":[{"id":i,"digit":v,"overrode_suggestion":v!=known[i]["suggested_digit"]} for i,v in sorted(out.items())],
        "unresolved":sorted(set(known)-set(out))}

def train(path,out):
    h,members=data(path)
    train_src=members["pendigits.tra"][1];test_src=members["pendigits.tes"][1]
    if (len(train_src),len(test_src))!=(7494,3498):
        raise ValueError("unexpected official split size")
    train_rows=unique(train_src)
    seen={x for x,_ in train_src}
    test_rows=[(x,y) for x,y in unique(test_src) if x not in seen]
    fit=[row for row in train_rows if int(identity(row[0])[:8],16)%5]
    dev=[row for row in train_rows if int(identity(row[0])[:8],16)%5==0]
    fitted={m:centroids(fit,k) for m,k in zip(MODES,(1,4,8))}
    d={m:result(dev,v,0.0) for m,v in fitted.items()}
    selected=max(MODES,key=lambda m:(d[m]["top1"],-MODES.index(m)))
    choices=[result(dev,fitted[selected],t) for t in (0.1,0.2,0.3,0.4,0.5,0.6)]
    eligible=[r for r in choices if r["high_margin"]>=100 and r["high_margin_correct"]/r["high_margin"]>=.99]
    threshold=min((r["review_margin_threshold"] for r in eligible),default=0.6)
    w={"schema":"labelrelay.weights.v1","selected":selected,"threshold":threshold,"attribution":AUTHOR,
       "source_sha256":h,"models":{m:centroids(train_rows,k) for m,k in zip(MODES,(1,4,8))}}
    dtest={m:result(test_rows,v,threshold) for m,v in w["models"].items()}
    majority=Counter(y for _,y in train_rows).most_common(1)[0][0]
    e={"source_digest":h,"member_sha256":{k:v[0] for k,v in members.items()},"raw_train":len(train_src),
       "raw_test":len(test_src),"train":len(train_rows),"fit":len(fit),"development":len(dev),
       "heldout":len(test_rows),"heldout_digest":identity(test_rows),"selected":selected,"threshold":threshold,
       "development_scores":d,"development_margin":choices,"heldout_scores":dtest,
       "majority_correct":sum(y==majority for _,y in test_rows)}
    x={"schema":"labelrelay.cases.v1","items":[{"id":f"uci-heldout-{i+1:02d}","coordinates":a} for i,(a,_) in enumerate(test_rows[:12])]}
    wh=sha(encode(w).encode())
    q=queue(x,w,wh)
    dec={"schema":"labelrelay.decisions.v1","queue_id":q["queue_id"],
         "items":[{"id":f"uci-heldout-{i+1:02d}","digit":test_rows[i][1]} for i in range(8)]}
    r=finalize(x,w,wh,q,dec)
    out.mkdir()
    for n,o in (("weights",w),("evaluation",e),("example",x),("example-queue",q),("example-decisions",dec),("example-labels",r)):
        output(out/(n+".json"),o)
    return e

def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("train");a.add_argument("archive",type=Path);a.add_argument("out",type=Path)
    a=sub.add_parser("queue");a.add_argument("cases",type=Path);a.add_argument("--weights",type=Path,default=RUN/"weights.json")
    a=sub.add_parser("finalize");a.add_argument("cases",type=Path);a.add_argument("queue",type=Path);a.add_argument("decisions",type=Path);a.add_argument("--weights",type=Path,default=RUN/"weights.json");a.add_argument("--require-complete",action="store_true")
    z=p.parse_args()
    try:
        if z.cmd=="train":
            ans=train(z.archive,z.out)
        else:
            w,h=load_weights(z.weights); x=read(z.cases)
            ans=queue(x,w,h) if z.cmd=="queue" else finalize(x,w,h,read(z.queue),read(z.decisions))
        print(encode(ans),end="")
        return 3 if z.cmd=="finalize" and z.require_complete and ans["unresolved"] else 0
    except (TypeError,ValueError,ArithmeticError,KeyError,OSError,zipfile.BadZipFile) as exc:
        print(f"LabelRelay: {exc}",file=sys.stderr);return 2

if __name__=="__main__":
    raise SystemExit(main())

