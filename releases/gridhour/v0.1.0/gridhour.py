"""Offline Tetouan historic demand audit and one-hour-ahead benchmark."""
import argparse,csv,datetime as dt,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
HEADER="DateTime,Temperature,Humidity,Wind Speed,general diffuse flows,diffuse flows,Zone 1 Power Consumption,Zone 2  Power Consumption,Zone 3  Power Consumption".split(",")
ZIP_SHA="3c4bf684161180937043a9fb65701a83d44b740b0d42f0492b6e7aec57ddbbfe"
CSV_SHA="ca8b2f30cf07dd872cb7f2aa45dac110ee38dbe5fc5910a6ff4bcc530dae3a40"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DEV=dt.datetime(2017,7,1)
TEST=dt.datetime(2017,10,1)
HOUR=dt.timedelta(hours=1)
def canonical(v):
    if isinstance(v,dict): return {k:canonical(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [canonical(x) for x in v]
    return int(v) if isinstance(v,float) and v.is_integer() else v
def j(v): return json.dumps(canonical(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b): return hashlib.sha256(b).hexdigest()
def parse(s):
    r=csv.reader(io.StringIO(s),strict=True)
    if next(r,[])!=HEADER: raise ValueError("incorrect UCI Tetouan source-format CSV header")
    rows={}
    for row in r:
        if not any(row): continue
        if len(row)!=9: raise ValueError(f"wrong field count on line {r.line_num}")
        t=dt.datetime.strptime(row[0],"%m/%d/%Y %H:%M")
        if t.minute%10 or t in rows: raise ValueError(f"off cadence or repeated timestamp on line {r.line_num}")
        vals=tuple(float(x) for x in row[1:])
        if any(not math.isfinite(v) for v in vals) or min(vals[-3:])<0: raise ValueError(f"nonfinite or negative zone datum on line {r.line_num}")
        rows[t]=(math.fsum(vals[-3:]), vals[0],vals[1])
    if not rows: raise ValueError("no measurements")
    return dict(sorted(rows.items()))
def source(p):
    b=p.read_bytes()
    if sha(b)!=ZIP_SHA: raise ValueError("training ZIP differs from pinned authentic source")
    with zipfile.ZipFile(io.BytesIO(b)) as z: b=z.read("Tetuan City power consumption.csv")
    if sha(b)!=CSV_SHA: raise ValueError("input CSV differs from pinned authentic source")
    return b.decode("utf-8")
def audit(rows):
    ts=list(rows)
    total=sum(int((b-a).total_seconds()//600)-1 for a,b in zip(ts,ts[1:]))
    gaps=[{"after":a.isoformat(),"before":b.isoformat(),"missing_10_minute_slots":int((b-a).total_seconds()//600)-1}
          for a,b in zip(ts,ts[1:]) if b-a>dt.timedelta(minutes=10)]
    by_day={}
    for t,v in rows.items():
        key=t.date().isoformat()
        d=by_day.setdefault(key,{"observations":0,"peak_aggregate":v[0],"peak_at":t.isoformat()})
        d["observations"]+=1
        if v[0]>d["peak_aggregate"]: d.update(peak_aggregate=v[0],peak_at=t.isoformat())
    for d in by_day.values(): d["peak_aggregate"]=round(d["peak_aggregate"],6)
    return {"rows":len(ts),"first":ts[0].isoformat(),"last":ts[-1].isoformat(),"missing_10_minute_slots":total,"gaps":gaps,"days":by_day}
def vector(rows,t):
    if t.minute: raise ValueError("forecast issue time must be a whole hour")
    missing=[q.isoformat() for q in (t,t-HOUR,t-23*HOUR,t-24*HOUR) if q not in rows]
    if missing: raise ValueError("missing required observation(s): "+", ".join(missing))
    now,tmp,hum=rows[t]
    a,b,c=(rows[t-i*HOUR][0] for i in (1,23,24))
    phase=(t.hour+1)%24*math.tau/24
    return [now,a,b,c,now-a,b-c,tmp,hum,math.sin(phase),math.cos(phase),int((t+HOUR).weekday()>=5)]
def examples(rows):
    out=[]
    for t in rows:
        if t.minute or t+HOUR not in rows: continue
        try: x=vector(rows,t)
        except ValueError: continue
        out.append((t+HOUR,x,rows[t+HOUR][0]))
    return out
def solve(a,b):
    a=[row[:]+[v] for row,v in zip(a,b)]
    for i in range(len(a)):
        k=max(range(i,len(a)),key=lambda k:abs(a[k][i]))
        a[i],a[k]=a[k],a[i]; q=a[i][i]
        if abs(q)<1e-12: raise ValueError("degenerate design")
        a[i]=[v/q for v in a[i]]
        for k in range(len(a)):
            if k!=i:
                q=a[k][i];a[k]=[x-q*y for x,y in zip(a[k],a[i])]
    return [r[-1] for r in a]
def select(x,kind): return x[:4] if kind=="lags" else x
def fit(data,kind,alpha):
    xx=[select(x,kind) for _,x,_ in data]; y=[y for _,_,y in data]; c=list(zip(*xx)); p=len(c)
    mean=[statistics.mean(a) for a in c]; scale=[statistics.pstdev(a) or 1 for a in c]
    v=[[(x-m)/s for x,m,s in zip(row,mean,scale)] for row in xx]; level=statistics.mean(y)
    a=[[math.fsum(row[i]*row[k] for row in v)+(alpha if i==k else 0) for k in range(p)] for i in range(p)]
    b=[math.fsum(row[i]*(o-level) for row,o in zip(v,y)) for i in range(p)]
    return {"kind":kind,"alpha":alpha,"mean":mean,"scale":scale,"level":level,"coef":solve(a,b)}
def predict(m,x): return max(0,m["level"]+math.fsum(c*(v-a)/s for c,v,a,s in zip(m["coef"],select(x,m["kind"]),m["mean"],m["scale"])))
def score(data,f):
    errors=[f(x)-y for _,x,y in data];return {"records":len(errors),"mae":round(statistics.mean(map(abs,errors)),6),"rmse":round(math.sqrt(statistics.mean(q*q for q in errors)),6)}
def train(rows):
    ex=examples(rows); a=[r for r in ex if r[0]<DEV]; b=[r for r in ex if DEV<=r[0]<TEST]; c=[r for r in ex if r[0]>=TEST]
    if not all((a,b,c)): raise ValueError("empty temporal split")
    candidates=[]
    for kind in ("lags","calendar_weather"):
        for alpha in (0.5,5,30):
            m=fit(a,kind,alpha); candidates.append({"kind":kind,"alpha":alpha,**score(b,lambda x:predict(m,x))})
    best=min(candidates,key=lambda q:q["mae"]); model=fit(a+b,best["kind"],best["alpha"])
    def spl(r):
        return {"records":len(r),"first":r[0][0].isoformat(),"last":r[-1][0].isoformat(),"targets_sha256":sha(("\n".join(t.isoformat() for t,_,_ in r)+"\n").encode())}
    e={"raw_rows":len(rows),"total_available_targets":len(ex),"fit_records":len(a+b),"splits":{"train":spl(a),"development":spl(b),"holdout":spl(c)},"selection":candidates,"selected":best,
       "holdout":{"model":score(c,lambda x:predict(model,x)),"persistence":score(c,lambda x:x[0]),"previous_day":score(c,lambda x:x[2])}}
    return {"schema":"gridhour.v1","scope":"Tetouan historical three-zone aggregate","attribution":CREDIT,"source_csv_sha256":CSV_SHA,"model":model},e
def validate(w):
    if w.get("schema")!="gridhour.v1" or w.get("attribution")!=CREDIT or w.get("source_csv_sha256")!=CSV_SHA: raise ValueError("wrong weights contract")
    m=w["model"]; n={"lags":4,"calendar_weather":11}.get(m["kind"])
    good=lambda v:type(v) in (int,float) and math.isfinite(v)
    if n is None or not good(m["level"]) or any(len(m[k])!=n or not all(map(good,m[k])) for k in ("mean","scale","coef")) or any(x<=0 for x in m["scale"]):
        raise ValueError("invalid coefficients")
    return w
def forecast(rows,w,issue=None):
    t=next(reversed(rows)) if issue is None else dt.datetime.fromisoformat(issue)
    if t.tzinfo is not None or t.second or t.microsecond: raise ValueError("issue must be a naive original site-local hour")
    x=vector(rows,t)
    return {"issue":t.isoformat(),"target":(t+HOUR).isoformat(),"prediction":round(predict(w["model"],x),6),
            "persistence":round(x[0],6),"previous_day":round(x[2],6),"scope":w["scope"],"units":"original source numerical scale"}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="cmd",required=True)
    for name in ("audit","forecast","train"):
        s=sub.add_parser(name);s.add_argument("input",type=Path)
        if name=="forecast":
            s.add_argument("--issue");s.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
        if name=="train":s.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="train":
            w,e=train(parse(source(a.input)));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",e)): (a.out/(n+".json")).write_text(j(v),encoding="utf-8")
            result=e
        else:
            rows=parse(a.input.read_text(encoding="utf-8"))
            if a.cmd=="audit": result=audit(rows)
            else: result=forecast(rows,validate(json.loads(a.weights.read_text(encoding="utf-8"))),a.issue)
        print(j(result),end="");return 0
    except (ValueError,OSError,TypeError,KeyError,csv.Error,zipfile.BadZipFile) as e: p.exit(2,f"error: {e}\n")
if __name__=="__main__": raise SystemExit(main())
