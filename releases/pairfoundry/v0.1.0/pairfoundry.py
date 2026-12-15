"""Turn local numeric profiles into leakage-aware preference-pair evidence."""
import argparse
from collections import Counter
import csv
from decimal import Decimal
from hashlib import sha256
from itertools import combinations
import json
import math
import re
from pathlib import Path
import sys
from zipfile import ZipFile, BadZipFile

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DATA_SHA="85117f968e8efe83ffe2c63e8dcbbba0bda86f8580f51e0c41e7c2b7bac52336"
ANCHOR=(0,1,2,3,4)
TARGET=(5,6,7,8,9)
NAMES=("art_galleries","dance_clubs","juice_bars","restaurants","museums","resorts",
       "parks_picnic_spots","beaches","theaters","religious_institutions")
HEADER=("row_id",*NAMES)

def dump(o):
    return json.dumps(o,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n"

def pack_hash(o):return sha256(dump(o).encode()).hexdigest()

def parse_score(t):
    if not isinstance(t,str) or not 0<len(t)<=10:
        raise ValueError("each score must be a decimal from 0 through 4")
    try:d=Decimal(t)
    except ArithmeticError as exc:raise ValueError("score is not decimal") from exc
    if not d.is_finite() or not 0<=d<=4:
        raise ValueError("score outside 0 through 4")
    s=d*1000
    if s!=s.to_integral_value():raise ValueError("scores permit at most three decimal digits")
    return int(s)

def read_rows(file,official=False,names=NAMES):
    data=csv.reader(file,strict=True)
    if not official and tuple(next(data,()))!=("row_id",*names):
        raise ValueError("unexpected input header; use the documented schema")
    seen=set()
    for i,r in enumerate(data):
        if official and i==0 and r and r[0].strip().casefold() in ("user id","userid","user_id"):
            continue
        if len(r)!=len(names)+1 or not 0<len(r[0])<=128 or not r[0].isprintable() or r[0] in seen:
            raise ValueError("invalid row width or duplicate/invalid row id")
        if i>=20000:raise ValueError("row count exceeds 20,000")
        seen.add(r[0])
        yield tuple(parse_score(v.strip()) for v in r[1:])

def unique(rows):
    rows=list(rows)
    if not rows:raise ValueError("no data rows")
    return sorted(set(rows)),len(rows)

def split(r):
    key=pack_hash(r)
    return "test" if int(key[:8],16)%5==0 else "fit"

def pairs(r,epsilon,indices=None,names=NAMES):
    for a,b in combinations(range(len(names)) if indices is None else indices,2):
        d=r[a]-r[b]
        if abs(d)>epsilon:
            yield {"preferred":names[a if d>0 else b],"other":names[b if d>0 else a],"gap_thousandths":abs(d)}

def export(rows,epsilon,names=NAMES):
    if not 0<=epsilon<=4000:raise ValueError("epsilon outside 0–4000 thousandths")
    uniq,total=unique(rows)
    for r in uniq:
        yield {"profile_fingerprint":pack_hash(r),"split":split(r),"pairs":list(pairs(r,epsilon,names=names))}

def solve(A,b):
    a=[list(r)+[v] for r,v in zip(A,b)]
    for k in range(len(a)):
        loc=max(range(k,len(a)),key=lambda j:abs(a[j][k]))
        a[k],a[loc]=a[loc],a[k]
        if abs(a[k][k])<1e-12:raise ValueError("singular design")
        den=a[k][k]; a[k]=[v/den for v in a[k]]
        for j in range(len(a)):
            if j!=k:
                scale=a[j][k];a[j]=[x-scale*y for x,y in zip(a[j],a[k])]
    return [round(r[-1],12) for r in a]

def xvec(values):
    if not isinstance(values,(list,tuple)) or len(values)!=5 or any(type(v)!=int or not 0<=v<=4000 for v in values):
        raise ValueError("provide five integer thousandths (0 to 4000)")
    return [1.0]+[v/1000 for v in values]

def predict(model,values):
    x=xvec(values)
    estimates=[max(0,min(4,math.fsum(a*b for a,b in zip(x,w)))) for w in model["weights"]]
    return {NAMES[k]:round(estimates[i],8) for i,k in enumerate(TARGET)}

def validate(m):
    if not isinstance(m,dict) or m.get("schema")!="stackweft.pairfoundry.v1" or m.get("attribution")!=CREDIT or m.get("anchor_categories")!=[NAMES[i] for i in ANCHOR] or m.get("target_categories")!=[NAMES[i] for i in TARGET]:
        raise ValueError("invalid coefficient metadata")
    if not isinstance(m.get("weights"),list) or len(m["weights"])!=5 or any(not isinstance(w,list) or len(w)!=6 or any(type(v) not in (int,float) or not math.isfinite(v) or abs(v)>100 for v in w) for w in m["weights"]):
        raise ValueError("invalid coefficient matrix")
    return m

def build(rows,threshold=250):
    u,n=unique(rows); f=[r for r in u if split(r)=="fit"]; h=[r for r in u if split(r)=="test"]
    if min(len(f),len(h))<30:raise ValueError("insufficient distinct data in one partition")
    X=[xvec(r[:5]) for r in f]
    xs=list(zip(*X)); A=[[math.fsum(x*y for x,y in zip(a,b))+(5 if i==j and i>0 else 0) for j,b in enumerate(xs)] for i,a in enumerate(xs)]
    co=[]; mu={}
    for q in TARGET:
        b=[math.fsum(x[j]*r[q]/1000 for x,r in zip(X,f)) for j in range(6)]
        co.append(solve(A,b));mu[NAMES[q]]=round(math.fsum(r[q] for r in f)/(len(f)*1000),8)
    m={"schema":"stackweft.pairfoundry.v1","attribution":CREDIT,"ridge":5,"anchor_categories":[NAMES[i] for i in ANCHOR],
       "target_categories":[NAMES[i] for i in TARGET],"weights":co}
    fit_good=base_good=good=0
    err=berr=0.
    for row in h:
        pr=predict(m,list(row[:5]))
        for q in TARGET:
            err+=abs(row[q]/1000-pr[NAMES[q]]);berr+=abs(row[q]/1000-mu[NAMES[q]])
        for pair in pairs(row,threshold,TARGET):
            a,b=pair["preferred"],pair["other"]
            good+=1
            # Ties get no credit; no arbitrary label advantage.
            fit_good+=pr[a]>pr[b]; base_good+=mu[a]>mu[b]
    e={"source_rows":n,"distinct_profiles":len(u),"exact_duplicate_rows_removed":n-len(u),"fit_profiles":len(f),"holdout_profiles":len(h),
       "fit_sha256":pack_hash(f),"holdout_sha256":pack_hash(h),"margin_thousandths":threshold,"heldout_informative_pairs":good,
       "fitted_correct":fit_good,"category_mean_correct":base_good,"fitted_mae":round(err/(len(h)*5),8),"category_mean_mae":round(berr/(len(h)*5),8)}
    ex=list(h[0][:5])
    return m,e,ex,predict(m,ex),h[0]

def fit(archive,dest):
    if sha256(archive.read_bytes()).hexdigest()!=DATA_SHA:raise ValueError("wrong source SHA-256")
    with ZipFile(archive) as z:
        rows=list(read_rows(z.read("tripadvisor_review.csv").decode("utf-8-sig").splitlines(),official=True))
    model,ev,ex,pred,row=build(rows)
    dest.mkdir(parents=True,exist_ok=True)
    for k,v in {"weights":model,"evaluation":ev,"example":ex,"example-result":pred}.items():
        (dest/(k+".json")).write_text(dump(v),encoding="utf-8")
    (dest/"example.csv").write_text(",".join(HEADER)+"\n"+"archival-example,"+",".join(f"{v/1000:.3f}" for v in row)+"\n",encoding="utf-8")

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="command",required=True)
    p=sub.add_parser("pairs");p.add_argument("csv",type=Path);p.add_argument("--minimum-gap",type=int,default=250);p.add_argument("--columns",nargs="+",help="2–20 explicit ordered custom label codes")
    f=sub.add_parser("fit");f.add_argument("archive",type=Path);f.add_argument("dest",type=Path)
    s=sub.add_parser("score");s.add_argument("weights",type=Path);s.add_argument("profile",type=Path)
    a=cli.parse_args()
    try:
        if a.command=="fit":fit(a.archive,a.dest)
        elif a.command=="score":
            m=validate(json.loads(a.weights.read_text(encoding="utf-8")))
            sys.stdout.write(dump(predict(m,json.loads(a.profile.read_text(encoding="utf-8")))))
        else:
            if a.csv.stat().st_size>6_000_000:raise ValueError("CSV exceeds 6 MB")
            names=tuple(a.columns) if a.columns else NAMES
            if not 2<=len(names)<=20 or len(set(names))!=len(names) or any(not re.fullmatch(r"[a-z][a-z0-9_]{0,63}",n) or n=="row_id" for n in names):
                raise ValueError("custom column codes must be unique lowercase identifiers")
            with a.csv.open(encoding="utf-8-sig",newline="") as f:
                # Validation and deduplication complete before output.
                r=list(read_rows(f,names=names))
                groups=export(r,a.minimum_gap,names)
                for g in groups: print(json.dumps(g,sort_keys=True,ensure_ascii=True,allow_nan=False))
    except (OSError,ValueError,TypeError,IndexError,KeyError,csv.Error,BadZipFile) as e:
        print(f"pairfoundry: {e}",file=sys.stderr);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
