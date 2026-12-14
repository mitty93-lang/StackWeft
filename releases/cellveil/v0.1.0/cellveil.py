"""CellVeil: bounded coarse local aggregate release with occupancy trend validation."""
import argparse
import csv
from datetime import datetime,timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import sys
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FIELDS=("SystemCodeNumber","Capacity","Occupancy","LastUpdated")
IDS=re.compile(r"[A-Za-z0-9_-]{1,48}")
DT=timedelta(minutes=30)
MIN=5
MINSNAP=8
BANDS=("morning","midday","afternoon")
WEIGHT_LIMIT=10.0

def dump(o):return json.dumps(o,indent=2,sort_keys=True,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,n):
    if p.stat().st_size>n:raise ValueError("file exceeds byte limit")
    return p.read_bytes()
def parse(b):
    def unique(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("duplicate JSON key")
            out[k]=v
        return out
    return json.loads(b,object_pairs_hook=unique)

def ingest(b):
    f=csv.DictReader(io.StringIO(b.decode("utf-8-sig")),strict=True)
    if tuple(f.fieldnames or ())!=FIELDS:raise ValueError("wrong four-field CSV contract")
    out={}
    for n,r in enumerate(f):
        if n>=150000 or None in r or any(r[k] is None for k in FIELDS):
            raise ValueError("row count or field contract exceeded")
        i=r["SystemCodeNumber"]
        if not IDS.fullmatch(i):raise ValueError("unsupported facility ID")
        t=datetime.strptime(r["LastUpdated"],"%Y-%m-%d %H:%M:%S")
        c=int(r["Capacity"]);o=int(r["Occupancy"])
        if not 0<c<=100000 or not 0<=o<=c:raise ValueError("capacity/occupancy outside expected range")
        h=t.replace(minute=0,second=0)+timedelta(minutes=30*((t.minute*60+t.second+900)//1800))
        if h.date()!=t.date() or not 8<=h.hour<=16:continue
        key=(h,i);entry=(t,o/c)
        if key in out and out[key][0]==t and out[key]!=entry:raise ValueError("conflicting same-time facility reading")
        if key not in out or entry[0]>out[key][0]:out[key]=entry
    if not out:raise ValueError("no adequately formatted measurements")
    return out

def raw_source(blob):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        zi=z.getinfo("dataset.csv")
        if zi.file_size>5_000_000:raise ValueError("source too large")
        lines=csv.DictReader(io.StringIO(z.read(zi).decode("utf-8-sig")),strict=True)
        if tuple(lines.fieldnames or ())!=FIELDS:raise ValueError("source schema mismatch")
        out=io.StringIO();w=csv.DictWriter(out,fieldnames=FIELDS,lineterminator="\n");w.writeheader()
        seen={};count=0;invalid=0;conflict=set();duplicates=0
        for row in lines:
            count+=1
            try:
                c=int(row["Capacity"]);o=int(row["Occupancy"])
                if not 0<c<=100000 or not 0<=o<=c:raise ValueError("bad ratio")
                ti=datetime.strptime(row["LastUpdated"],"%Y-%m-%d %H:%M:%S")
                if not IDS.fullmatch(row["SystemCodeNumber"]):raise ValueError("bad facility ID")
            except (TypeError,ValueError):invalid+=1;continue
            key=(row["SystemCodeNumber"],ti)
            if key in seen:
                duplicates+=1
                if seen[key]!=row:conflict.add(key)
            else:seen[key]=row
        for k,row in sorted(seen.items()):
            if k not in conflict:w.writerow(row)
        return out.getvalue().encode(),{"rows":count,"invalid_ratios_or_fields":invalid,
            "duplicate_exact_times":duplicates,"conflicting_time_facility_keys":len(conflict)}

def bucket(t):
    i=t.isocalendar()
    return f"{i.year}-W{i.week:02d}",BANDS[0 if t.hour<11 else (1 if t.hour<14 else 2)]
def snapshots(rows):
    by={}
    for (h,i),(t,x) in sorted(rows.items()):
        by.setdefault(h,{})[i]=x
    return by

def avg(x):return statistics.fmean(x)
def features(cur,prev,h,form):
    change=0 if prev is None else cur-prev
    return [change] if form=="drift" else [change,cur-.5,(h.hour+h.minute/60-12)/5]
def validate(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","form","coefficients"} or w["schema"]!="cellveil.trend.v1":
        raise ValueError("unknown model shape")
    q=w["coefficients"];k=w["form"]
    if k not in ("drift","profile") or not isinstance(q,list) or len(q)!=(2 if k=="drift" else 4) or any(type(v) not in (int,float) or not -WEIGHT_LIMIT<=v<=WEIGHT_LIMIT for v in q):
        raise ValueError("invalid fitted coefficients")
    return w
def model(w,cur,prev,h):
    x=features(cur,prev,h,w["form"]);c=w["coefficients"]
    return max(0.,min(1.,cur+c[0]+math.fsum(a*b for a,b in zip(c[1:],x))))
def fit(rows,form,penalty):
    x=[[1.,*features(cur,prev,t,form)] for t,cur,prev,nxt in rows];y=[nxt-cur for t,cur,prev,nxt in rows];n=len(x[0])
    a=[[math.fsum(v[i]*v[j] for v in x)+(penalty if i==j and i else 0) for j in range(n)]
       +[math.fsum(v[i]*d for v,d in zip(x,y))] for i in range(n)]
    for i in range(n):
        k=max(range(i,n),key=lambda j:abs(a[j][i]));a[i],a[k]=a[k],a[i]
        f=a[i][i];a[i]=[v/f for v in a[i]]
        for k in range(n):
            if k!=i:
                f=a[k][i];a[k]=[x-f*y for x,y in zip(a[k],a[i])]
    return validate({"schema":"cellveil.trend.v1","attribution":OWNER,"form":form,"coefficients":[round(r[-1],12) for r in a]})
def fit_rows(ss):
    out=[]
    for t,now in sorted(ss.items()):
        if (t-DT).date()!=t.date() or (t+DT).date()!=t.date() or t-DT not in ss or t+DT not in ss:
            continue
        past=ss[t-DT];nxt=ss[t+DT];people=sorted(now.keys()&past.keys()&nxt.keys())
        if len(people)>=MIN:
            u,v,y=(avg(d[p] for p in people) for d in (now,past,nxt));out.append((t,u,v,y))
    return out
def mae(rows,pred):
    return round(avg(abs(pred(t,u,v)-y) for t,u,v,y in rows),10)
def coarse(r):
    return round(round(r*20)/20,2)

def release(raw,wb):
    b=ingest(raw);ss=snapshots(b);w=validate(parse(wb))
    groups={};pools={}
    for (t,i),(ti,v) in sorted(b.items()):
        k=bucket(t);groups.setdefault(k,{}).setdefault(i,[]).append(v)
    for t,now in sorted(ss.items()):
        past=ss.get(t-DT,{})
        shared=sorted(now.keys()&past.keys())
        dest=t+DT
        if not 8<=dest.hour<=16 or len(shared)<MIN:
            continue
        cur=avg(now[i] for i in shared);prev=avg(past[i] for i in shared)
        pools.setdefault(bucket(t),[]).append((model(w,cur,prev,t),cur))
    report=[]
    for k,d in sorted(groups.items()):
        row={"week":k[0],"daypart":k[1]}
        if len(d)<MIN:
            report.append({**row,"status":"suppressed","occupancy_band":None,"next_snapshot_model_band":None,"next_snapshot_persistence_band":None});continue
        x=avg(avg(a) for a in d.values());q=pools.get(k,[])
        report.append({**row,"status":"coarse","occupancy_band":coarse(x),
                       "next_snapshot_model_band":coarse(avg(m for m,b in q)) if len(q)>=MINSNAP else None,
                       "next_snapshot_persistence_band":coarse(avg(b for m,b in q)) if len(q)>=MINSNAP else None})
    return {"schema":"cellveil.public-coarse.v1","attribution":OWNER,
            "policy":{"minimum_facilities":MIN,"minimum_forecast_snapshots":MINSNAP,"band_step":0.05,"grid":"ISO week × fixed source-clock hour bands"},
            "cells":report}

def verify(raw,wb,pub):
    expected=release(raw,wb)
    if parse(pub)!=expected:raise ValueError("public summary does not exactly match approved transformation")
    # Private review receipt: never include source fingerprints in the public report.
    return {"schema":"cellveil.local-receipt.v1","attribution":OWNER,
            "raw_sha256":sha(raw),"weights_sha256":sha(wb),"public_report_sha256":sha(pub),
            "verified_cells":len(expected["cells"]),"result":"exact_semantic_replay"}

def train(blob,out):
    raw,counts=raw_source(blob);b=ingest(raw);r=fit_rows(snapshots(b));days=sorted({t.date() for t,u,v,y in r})
    if len(days)<30:raise ValueError("insufficient measured days")
    a=days[len(days)*3//5];c=days[len(days)*4//5]
    rr=[x for x in r if x[0].date()<a];dd=[x for x in r if a<=x[0].date()<c];hh=[x for x in r if x[0].date()>=c]
    pool=[(f,p,fit(rr,f,p)) for f in ("drift","profile") for p in (.01,.1,1.)]
    f,p,w=min(pool,key=lambda z:(mae(dd,lambda t,u,v:model(z[2],u,v,t)),z[:2]))
    wb=dump(w).encode()
    ev={"attribution":OWNER,"source_sha256":sha(blob),"source_counts":counts,"fit_count":len(rr),"development_count":len(dd),"test_count":len(hh),
        "first_development_date":a.isoformat(),"first_test_date":c.isoformat(),"last_test_date":days[-1].isoformat(),
        "test_sha256":sha(dump([[t.isoformat(),u,v,y] for t,u,v,y in hh]).encode()),
        "selected_form":f,"penalty":p,"heldout_model_mae":mae(hh,lambda t,u,v:model(w,u,v,t)),
        "heldout_persistence_mae":mae(hh,lambda t,u,v:u),
        "heldout_drift_mae":mae(hh,lambda t,u,v:max(0,min(1,2*u-v)))}
    # Use a real narrow slice from the licensed original export.
    day=hh[0][0].date();chosen={(day+timedelta(days=n)).isoformat() for n in range(3)}
    sites=sorted({i for t,i in b if t.date()==day})[:10]
    io2=io.StringIO();wr=csv.writer(io2,lineterminator="\n");wr.writerow(FIELDS)
    # Preserve exact source rows for the worked example, selecting a real two-hour span.
    for row in csv.reader(io.StringIO(raw.decode("utf-8"))):
        if row and row[0] in sites and row[3][:10] in chosen and "08"<=row[3][11:13]<="13":
            wr.writerow(row)
    ib=io2.getvalue().encode();pb=dump(release(ib,wb)).encode()
    out.mkdir(parents=True,exist_ok=True)
    for name,data in (("weights.json",wb),("evaluation.json",dump(ev).encode()),("example.csv",ib),
        ("example-public.json",pb),("example-local-receipt.json",dump(verify(ib,wb,pb)).encode())):
        (out/name).write_bytes(data)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("report","verify"):
        q=s.add_parser(k);q.add_argument("input",type=Path);q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="verify":q.add_argument("report",type=Path)
    q=s.add_parser("train");q.add_argument("archive",type=Path);q.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(read(a.archive,2_000_000),a.output);return 0
        raw=read(a.input,12_000_000);wb=read(a.weights,100000)
        r=release(raw,wb) if a.cmd=="report" else verify(raw,wb,read(a.report,3_000_000))
        print(dump(r),end="");return 0
    except (TypeError,ValueError,KeyError,OSError,csv.Error,zipfile.BadZipFile) as e:
        print(f"cellveil: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
