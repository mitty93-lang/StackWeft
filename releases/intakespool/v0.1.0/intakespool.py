"""IntakeSpool: local transactional ingestion for archived numeric tables."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sqlite3
import statistics
import sys
import zipfile

AUTHOR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SCHEMA=("AT","AP","AH","AFDP","GTEP","TIT","TAT","TEY","CDP","CO","NOX")
FEATURES=("AT","AP","AH","AFDP","GTEP","TIT","TAT","TEY","CDP")
YEARS=(2011,2012,2013,2014,2015)
RANGE=(1900,2200)
RUN=Path(__file__).resolve().parent/"verified-run"
SOURCE="https://doi.org/10.24432/C5WC95"
MODES=("linear","square","interactions")

def hashb(b):
    return hashlib.sha256(b).hexdigest()

def encode(obj):
    return json.dumps(obj,sort_keys=True,indent=2,allow_nan=False)+"\n"

def hobj(obj):
    return hashb(encode(obj).encode())

def save(path,obj):
    with path.open("x",encoding="utf-8",newline="\n") as f:
        f.write(encode(obj))

def number(v):
    if type(v) not in (float,int) or not math.isfinite(v) or abs(v)>100000:
        raise ValueError("invalid numeric field")
    return v

def parse(raw):
    if len(raw)>12_000_000:
        raise ValueError("CSV exceeds allowed batch size")
    rdr=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    header=[x.strip().upper() for x in next(rdr,[])]
    if len(set(header))!=len(SCHEMA) or set(header)!=set(SCHEMA):
        raise ValueError("wrong recorded sensor columns")
    ind=[header.index(k) for k in SCHEMA]
    out=[]
    for st in rdr:
        if len(st)!=len(SCHEMA):
            raise ValueError("bad sensor row width")
        vals=tuple(number(float(st[i])) for i in ind)
        if vals[-1]<0 or vals[-2]<0:
            raise ValueError("negative measured gas concentration")
        out.append(vals)
    if not out or len(out)>100000:
        raise ValueError("empty or oversized batch")
    return out

def dataset(path):
    if path.stat().st_size>20_000_000:
        raise ValueError("training archive too large")
    b=path.read_bytes()
    ds={};digests={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for y in YEARS:
            lim=[v for v in z.infolist() if re.fullmatch("gt_"+str(y)+r"\.csv",v.filename.rsplit("/",1)[-1],re.I)]
            if len(lim)!=1 or lim[0].file_size>12_000_000:
                raise ValueError("missing or ambiguous year")
            x=z.read(lim[0]);ds[y]=parse(x);digests[str(y)]=hashb(x)
    return hashb(b),ds,digests

def design(z,kind):
    if kind=="at":
        return (1,z[0])
    if kind=="linear":
        return (1,*z)
    if kind=="square":
        return (1,*z,*(u*u for u in z))
    return (1,*z,*(z[i]*z[j] for i in range(len(z)) for j in range(i,len(z))))

def solve(a,b):
    n=len(b)
    for i in range(n):
        k=max(range(i,n),key=lambda j:abs(a[j][i]))
        a[i],a[k]=a[k],a[i];b[i],b[k]=b[k],b[i]
        d=a[i][i]
        if abs(d)<1e-10:
            raise ValueError("singular model")
        a[i]=[v/d for v in a[i]];b[i]/=d
        for j in range(n):
            if j==i:
                continue
            m=a[j][i];a[j]=[v-m*w for v,w in zip(a[j],a[i])];b[j]-=m*b[i]
    return [round(v,9) for v in b]

def normalize(r,means,sds):
    return [(v-u)/s for v,u,s in zip(r,means,sds)]

def fit(rows,k,lam):
    cols=list(zip(*(r[:9] for r in rows)))
    means=[round(statistics.mean(col),9) for col in cols]
    sds=[round(statistics.pstdev(col),9) or 1 for col in cols]
    n=len(design([0]*9,k))
    a=[[0.0]*n for _ in range(n)]; b=[0.0]*n
    for row in rows:
        x=design(normalize(row,means,sds),k);y=row[-1]
        for i in range(n):
            b[i]+=x[i]*y
            for j in range(i+1):
                a[i][j]+=x[i]*x[j]
    for i in range(n):
        for j in range(i):
            a[j][i]=a[i][j]
        if i:
            a[i][i]+=lam
    return {"kind":k,"ridge":lam,"means":means,"sds":sds,"coefficients":solve(a,b)}

def predict(w,row):
    x=design(normalize(row,w["means"],w["sds"]),w["kind"])
    return round(sum(a*b for a,b in zip(x,w["coefficients"])),8)

def err(rows,m,median):
    return round(statistics.mean(abs((predict(m,x) if m else median)-x[-1]) for x in rows),8)

def sketch(): return sqlite3.connect(":memory:")

def schema(c):
    c.execute("CREATE TABLE IF NOT EXISTS batches(year INTEGER PRIMARY KEY,sha TEXT NOT NULL,n INTEGER NOT NULL,rows_sha TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS samples(year INTEGER NOT NULL,i INTEGER NOT NULL,value TEXT NOT NULL,PRIMARY KEY(year,i),FOREIGN KEY(year) REFERENCES batches(year))")

def ingest(c,year,raw,expected,expected_parent=None):
    if not RANGE[0]<=year<=RANGE[1] or not re.fullmatch("[a-f0-9]{64}",expected):
        raise ValueError("invalid batch year or explicit expected digest")
    sh=hashb(raw)
    if sh!=expected:
        raise ValueError("source integrity failure")
    rows=parse(raw)
    c.execute("PRAGMA foreign_keys = ON")
    c.execute("BEGIN IMMEDIATE")
    try:
        schema(c)
        prior=c.execute("SELECT sha,n,rows_sha FROM batches WHERE year=?",(year,)).fetchone()
        if prior:
            if prior!=(sh,len(rows),hobj(rows)):
                raise ValueError("conflicting SHA for existing year")
            status="replayed"
        else:
            tip=c.execute("SELECT max(year) FROM batches").fetchone()[0]
            if tip!=expected_parent or (tip is not None and year<=tip):
                raise ValueError("batch checkpoint mismatch or out-of-order append")
            c.execute("INSERT INTO batches VALUES(?,?,?,?)",(year,sh,len(rows),hobj(rows)))
            c.executemany("INSERT INTO samples VALUES(?,?,?)",
                          ((year,i,encode(row)) for i,row in enumerate(rows,1)))
            status="loaded"
        c.commit()
    except Exception:
        c.rollback();raise
    return {"schema":"intakespool.ingest.v1","year":year,"source_sha256":sh,
            "status":status,"rows":len(rows)}

def loaded(c,year):
    prior=c.execute("SELECT sha,n,rows_sha FROM batches WHERE year=?",(year,)).fetchone()
    if not prior:
        raise ValueError("year not ingested")
    rows=c.execute("SELECT i,value FROM samples WHERE year=? ORDER BY i",(year,)).fetchall()
    if [i for i,_ in rows]!=list(range(1,prior[1]+1)):
        raise ValueError("stored batch row-count or ordinal mismatch")
    out=[tuple(json.loads(v)) for _,v in rows]
    if any(len(r)!=len(SCHEMA) or any(number(v)!=v for v in r) for r in out):
        raise ValueError("invalid stored row")
    if hobj(out)!=prior[2]:
        raise ValueError("stored batch digest mismatch")
    return prior[0],out

def audit(c,year,w,wh):
    pin,rows=loaded(c,year)
    median=w["training_median"]
    m=w["models"][w["selected"]]
    by=[]
    for i,row in enumerate(rows,1):
        pr=predict(m,row)
        by.append({"ordinal":i,"observed_nox_mg_m3":row[-1],"reference_nox_mg_m3":pr,
                   "difference_mg_m3":round(row[-1]-pr,8),
                   "feature_range_review":any(abs(z)>4 for z in normalize(row,m["means"],m["sds"]))})
    return {"schema":"intakespool.audit.v1","source_sha256":pin,"weights_sha256":wh,
            "year":year,"row_count":len(rows),"mean_absolute_difference_mg_m3":err(rows,m,median),
            "rows_sha256":hobj(by),"rows":by,"retrospective_only":True}

def weights(path):
    if path.stat().st_size>100000: raise ValueError("weights too large")
    raw=path.read_bytes();w=json.loads(raw)
    if w["schema"]!="intakespool.weights.v1" or w["attribution"]!=AUTHOR or w["selected"] not in MODES or set(w["models"])!=set((*MODES,"at")):
        raise ValueError("weights identity mismatch")
    number(w["training_median"])
    for k,m in w["models"].items():
        if m["kind"]!=k or len(m["means"])!=9 or len(m["sds"])!=9 or any(number(v)<=0 for v in m["sds"]) or len(m["coefficients"])!=len(design([0]*9,k)):
            raise ValueError("invalid model shape")
        for v in (*m["means"],*m["coefficients"]): number(v)
    return w,hashb(raw)

def train(path,out):
    sh,rows,pins=dataset(path)
    counts={str(y):len(rows[y]) for y in YEARS}
    if sum(counts.values())!=36733:
        raise ValueError("unexpected authentic dataset count")
    tr=rows[2011]+rows[2012]+rows[2013]; dev=rows[2014]; ts=rows[2015]
    choices={}
    for mode in MODES:
        for lam in (25,500):
            choices[(mode,lam)]=err(dev,fit(tr,mode,lam),0)
    ordered=sorted(choices,key=lambda p:(choices[p],MODES.index(p[0]),p[1]))
    selected=ordered[0][0]
    # Choose among historical development budgets only and then freeze.
    fit_rows=tr+dev
    models={k:fit(fit_rows,k,next(l for mode,l in ordered if mode==k)) for k in MODES}
    models["at"]=fit(fit_rows,"at",0)
    median=statistics.median(x[-1] for x in fit_rows)
    w={"schema":"intakespool.weights.v1","attribution":AUTHOR,"selected":selected,
       "source_sha256":sh,"training_median":median,"models":models}
    score={k:err(ts,m,median) for k,m in models.items()};score["median"]=err(ts,None,median)
    e={"schema":"intakespool.evaluation.v1","source_sha256":sh,"source_year_sha256":pins,
       "years":counts,"fit_rows":len(tr),"development_rows":len(dev),"refit_rows":len(fit_rows),
       "heldout_rows":len(ts),"heldout_sha256":hobj(ts),"selected":selected,
       "development_mae_mg_m3":{f"{k}:{a}":v for (k,a),v in choices.items()},"holdout_mae_mg_m3":score}
    out.mkdir()
    block=io.StringIO(newline=""); wr=csv.writer(block,lineterminator="\n")
    wr.writerow(SCHEMA);wr.writerows(ts[:16])
    source=block.getvalue().encode(); pin=hashb(source)
    (out/"example.csv").write_bytes(source)
    c=sketch();expected=ingest(c,2015,source,pin)
    save(out/"weights.json",w);save(out/"evaluation.json",e)
    save(out/"example-load.json",expected)
    save(out/"example-audit.json",audit(c,2015,w,hashb(encode(w).encode())))

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="cmd",required=True)
    t=sub.add_parser("train");t.add_argument("archive",type=Path);t.add_argument("out",type=Path)
    a=sub.add_parser("load");a.add_argument("db",type=Path);a.add_argument("year",type=int);a.add_argument("source",type=Path);a.add_argument("sha256");a.add_argument("--expected-parent",type=int)
    a=sub.add_parser("audit");a.add_argument("db",type=Path);a.add_argument("year",type=int);a.add_argument("--weights",type=Path,default=RUN/"weights.json")
    z=p.parse_args()
    try:
        if z.cmd=="train":
            train(z.archive,z.out);return 0
        if z.cmd=="load":
            if z.source.stat().st_size>12_000_000:raise ValueError("source too large")
            with sqlite3.connect(z.db,timeout=3) as c:
                out=ingest(c,z.year,z.source.read_bytes(),z.sha256,z.expected_parent)
        else:
            w,wh=weights(z.weights)
            with sqlite3.connect(z.db.resolve().as_uri()+"?mode=ro",uri=True,timeout=3) as c:
                out=audit(c,z.year,w,wh)
        print(encode(out),end="");return 0
    except (ValueError,TypeError,ArithmeticError,KeyError,OSError,sqlite3.Error,zipfile.BadZipFile,csv.Error) as e:
        print(f"IntakeSpool: {e}",file=sys.stderr);return 2

if __name__=="__main__":
    raise SystemExit(main())

