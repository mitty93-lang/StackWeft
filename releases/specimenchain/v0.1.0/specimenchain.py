"""SpecimenChain: trace numerical image-feature research data and validate a fitted classification artifact."""
import argparse
import csv
from collections import Counter,defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import statistics
import sys
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DOI="10.24432/C56C76"
N=4
FILES=("prepared.json","weights.json","evaluation.json","example.json","example-result.json","lineage.json")
HEADER=["150","4","setosa","versicolor","virginica"]

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def small(p,size):
    if p.stat().st_size>size:raise ValueError("artifact exceeds size limit")
    return p.read_bytes()
def parse(b):
    def unique(items):
        o={}
        for k,v in items:
            if k in o:raise ValueError("duplicate object key")
            o[k]=v
        return o
    return json.loads(b,object_pairs_hook=unique)
def vec(x,ch=N):
    if not isinstance(x,(list,tuple)) or len(x)!=ch or any(type(v) not in (int,float) or not -1e7<=v<=1e7 for v in x):
        raise ValueError("numeric feature shape or range mismatch")
    return tuple(float(v) for v in x)
def ids(x):
    if type(x)!=int or not 1<=x<=999:raise ValueError("invalid archive group/record ID")
    return x
def key(x):return sha(dump(list(x)).encode())

def prepare(blob):
    raw=blob
    try:
        f=csv.reader(io.StringIO(raw.decode("utf-8-sig")),strict=True)
        if next(f,None)!=HEADER:
            raise ValueError("unexpected pinned scikit-learn Iris header")
        out={}; collisions=set(); count=0
        for i,r in enumerate(f,start=1):
            if not r or not any(c.strip() for c in r):continue
            if len(r)!=N+1 or r[4] not in ("0","1","2"):raise ValueError("unexpected source feature/target column")
            g=ids(int(r[4])+1);x=vec([float(y) for y in r[:4]])
            count+=1;out[(g,i)]=x
        if count!=150:raise ValueError("expected all 150 historical Iris observations")
    except OverflowError as e:
        raise ValueError("invalid numerical source feature") from e
    groups=defaultdict(list)
    for (g,i),x in sorted(out.items()):
        if (g,i) not in collisions:groups[key(x)].append((g,i,x))
    dups=sum(len(x) for x in groups.values() if len(x)>1)
    rows=[]
    for h,v in sorted(groups.items()):
        if len(v)>1:continue
        g,i,x=v[0];rows.append((g,i,list(x)))
    return {"schema":"specimenchain.feature-snapshot.v1","attribution":OWNER,"source_doi":DOI,"license":"CC BY 4.0",
            "source_sha256":sha(blob),"csv_sha256":sha(raw),"columns":N,"source_rows":count,
            "duplicate_id_rows_excluded":len(collisions),"duplicate_vector_rows_excluded":dups,"records":rows}

def split(p):
    group=defaultdict(list)
    for g,i,x in p["records"]:group[g].append((g,i,x))
    tr=[];dv=[];ts=[];missing=[]
    for g,r in sorted(group.items()):
        r=sorted(r,key=lambda z:key(z[2]));k=len(r)
        if k<6:
            missing.append(g);continue
        a=max(4,k*3//5);b=max(a+1,k*4//5)
        tr+=r[:a];dv+=r[a:b];ts+=r[b:]
    if not tr or not dv or not ts:raise ValueError("insufficient known categories in structured split")
    return tr,dv,ts,missing
def train(rows,form,ch=N):
    x=[vec(r[2][:ch],ch) for r in rows]
    mean=[statistics.fmean(v[j] for v in x) for j in range(ch)]
    sd=[max(1e-9,statistics.pstdev(v[j] for v in x)) for j in range(ch)]
    x=[[(a-b)/c for a,b,c in zip(v,mean,sd)] for v in x]
    cats={}
    for g in sorted(set(r[0] for r in rows)):
        group=[v for v,r in zip(x,rows) if r[0]==g]
        cats[str(g)]={"mean":[round(statistics.fmean(v[j] for v in group),11) for j in range(ch)],
            "variance":[round(max(.15,statistics.pvariance(v[j] for v in group)),11) if form=="variance" else 1. for j in range(ch)]}
    return {"form":form,"count":ch,"mean":[round(t,11) for t in mean],"sd":[max(1e-9,round(t,11)) for t in sd],"categories":cats}

def validate(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","prepared_sha256","fit"} or w["schema"]!="specimenchain.weights.v1":
        raise ValueError("unknown weights format")
    if not isinstance(w["prepared_sha256"],str) or len(w["prepared_sha256"])!=64 or any(c not in "0123456789abcdef" for c in w["prepared_sha256"]):
        raise ValueError("invalid expected data digest")
    m=w["fit"];d=m["count"]
    if d!=N or m["form"] not in ("centroid","variance") or not isinstance(m["categories"],dict) or not 2<=len(m["categories"])<=100:
        raise ValueError("invalid specimen model contract")
    vec(m["mean"]);v=vec(m["sd"])
    if min(v)<1e-9:raise ValueError("model scale too small")
    for k,z in m["categories"].items():
        ids(int(k));vec(z["mean"]);v=vec(z["variance"])
        if min(v)<.15:raise ValueError("invalid learned variance")
    return w

def ranking(x,m):
    d=m["count"];v=[(t-b)/a for t,b,a in zip(x[:d],m["mean"],m["sd"])]
    return sorted(((int(g),round(math.fsum((a-b)**2/c+math.log(c) for a,b,c in zip(v,z["mean"],z["variance"])),9))
                   for g,z in m["categories"].items()),key=lambda y:(y[1],y[0]))
def stat(rows,model):
    q1=0;q2=0
    for g,i,x in rows:
        c=ranking(x,model);q1+=c[0][0]==g;q2+=g in [n for n,_ in c[:2]]
    return {"count":len(rows),"top1":q1,"top2":q2}

def infer(ib,wb):
    m=validate(parse(wb));q=parse(ib)
    if not isinstance(q,list) or not 1<=len(q)<=1000:raise ValueError("request requires 1–1,000 vectors")
    return {"schema":"specimenchain.retrieval.v1","attribution":OWNER,"weights_sha256":sha(wb),
            "prepared_sha256":m["prepared_sha256"],"input_sha256":sha(ib),
            "rows":[{"input_index":i+1,"candidate_group_codes":[c for c,s in ranking(vec(r),m["fit"])[:2]]} for i,r in enumerate(q)]}

def build(blob):
    p=prepare(blob);pb=dump(p).encode();tr,dv,test,omit=split(p)
    a=train(tr,"centroid");b=train(tr,"variance");ref=train(tr,"centroid",2)
    options={"centroid":a,"variance":b};dev={k:stat(dv,m) for k,m in options.items()}
    winner=max(dev,key=lambda k:(dev[k]["top1"],dev[k]["top2"],k))
    w=validate({"schema":"specimenchain.weights.v1","attribution":OWNER,"prepared_sha256":sha(pb),"fit":options[winner]})
    wb=dump(w).encode()
    result={"attribution":OWNER,"prepared_sha256":sha(pb),"source_sha256":sha(blob),"source_rows":p["source_rows"],
            "prepared_rows":len(p["records"]),"groups_withheld_low_support":omit,"included_groups":len(w["fit"]["categories"]),
            "fit_count":len(tr),"development_count":len(dv),"selected":winner,"development":dev,
            "heldout_sha256":sha(dump(test).encode()),
            "test":{"centroid":stat(test,a),"variance":stat(test,b),"sepal_only":stat(test,ref)}}
    eb=dump(result).encode();ib=dump([r[2] for r in test[:5]]).encode();ob=dump(infer(ib,wb)).encode()
    outputs={"prepared.json":pb,"weights.json":wb,"evaluation.json":eb,"example.json":ib,"example-result.json":ob}
    parents={"prepared.json":["upstream.csv"],"weights.json":["prepared.json"],"evaluation.json":["prepared.json","weights.json"],
             "example.json":["prepared.json"],"example-result.json":["weights.json","example.json"]}
    receipt={"schema":"specimenchain.lineage.v1","attribution":OWNER,"dataset_doi":DOI,"license":"CC BY 4.0",
             "nodes":{"upstream.csv":{"sha256":sha(blob),"bytes":len(blob),"parents":[]},
                      **{n:{"sha256":sha(b),"bytes":len(b),"parents":parents[n]} for n,b in outputs.items()}}}
    outputs["lineage.json"]=dump(receipt).encode()
    return outputs

def verify(blob,folder):
    expected=build(blob)
    for k in FILES:
        g=small(folder/k,3_000_000)
        if g!=expected[k]:raise ValueError("different bytes or lineage at "+k)
    return {"schema":"specimenchain.verify.v1","attribution":OWNER,
            "source_sha256":sha(blob),"lineage_sha256":sha(expected["lineage.json"]),
            "verified_artifacts":list(FILES),"result":"fully_reproduced"}

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("prepare","train","verify"):
        q=s.add_parser(k);q.add_argument("archive",type=Path)
        if k!="prepare":q.add_argument("folder",type=Path)
    q=s.add_parser("retrieve");q.add_argument("input",type=Path)
    q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
    a=p.parse_args()
    try:
        if a.cmd=="retrieve":
            print(dump(infer(small(a.input,900000),small(a.weights,900000))),end="");return 0
        b=small(a.archive,1800000)
        if a.cmd=="prepare":
            print(dump(prepare(b)),end="");return 0
        if a.cmd=="verify":
            print(dump(verify(b,a.folder)),end="");return 0
        out=build(b);a.folder.mkdir(parents=True,exist_ok=True)
        for k,v in out.items():(a.folder/k).write_bytes(v)
        return 0
    except (TypeError,ValueError,KeyError,OSError,csv.Error,OverflowError,zipfile.BadZipFile) as e:
        print(f"specimenchain: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
