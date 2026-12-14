"""ThermoLite: small, offline temperature forecast/reconciliation; original code MIT."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import io
import json
import math
from pathlib import Path
import sys
import zipfile

OWNER = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES = ("recent_indoor_change", "other_room_gap", "outdoor_gap", "scaled_irradiance")
DATA = ("NEW-DATA-1.T15.txt", "NEW-DATA-2.T15.txt")
HOUR = timedelta(hours=1)
IDS = ("time_utc", "indoor_c", "other_room_c", "outdoor_c", "irradiance_w_m2")
LIMIT = 20000


def digest(data):
    return hashlib.sha256(data).hexdigest()


def render(x):
    return json.dumps(x, sort_keys=True, indent=2, allow_nan=False) + "\n"


def num(x, lo, hi):
    v = float(x)
    if not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError("numeric value out of range")
    return v


def timeparse(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def timestamp(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def readings(values):
    return tuple(num(x, -60, 80) if i < 3 else num(x, -50, 2500)
                 for i, x in enumerate(values))


def source(zbytes):
    streams = []
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        for name in DATA:
            rec = z.getinfo(name)
            if rec.file_size > 600000:
                raise ValueError("source member exceeds bound")
            data = {}
            for line in z.read(rec).decode("latin-1").splitlines():
                if not line.strip() or line.lstrip().startswith("#"):
                    continue
                tok = line.split()
                try:
                    if len(tok) != 24:
                        raise ValueError("unexpected source column count")
                    raw = " ".join(tok[:2])
                    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S",
                                "%d/%m/%Y %H:%M", "%d/%m/%Y %H:%M:%S"):
                        try:
                            t = datetime.strptime(raw, fmt)
                            break
                        except ValueError:
                            pass
                    else:
                        raise ValueError(f"invalid source timestamp: {raw}")
                    row = readings([tok[2], tok[3], tok[21], tok[17]])
                except ValueError:
                    continue
                if t in data:
                    raise ValueError("duplicate UCI timestamp")
                data[t] = row
            if not data:
                raise ValueError("no usable UCI rows in " + name)
            streams.append(data)
    return streams


def read_csv(b):
    d = {}
    rows = csv.DictReader(io.StringIO(b.decode("utf-8-sig")), strict=True)
    if tuple(rows.fieldnames or ()) != IDS:
        raise ValueError("use the exact five column headings in the guide")
    for row in rows:
        if None in row or len(d) >= LIMIT:
            raise ValueError("extra CSV columns or too many readings")
        if any(row[k] is None for k in IDS):
            raise ValueError("record is missing CSV fields")
        t = timeparse(row[IDS[0]])
        if t in d:
            raise ValueError("duplicate observation timestamp")
        d[t] = readings([row[k] for k in IDS[1:]])
    if not d:
        raise ValueError("no readings")
    return d


def make(t, d):
    cur, other, outside, sun = d[t]
    lag = d[t-HOUR][0]
    return [cur-lag, other-cur, outside-cur, sun/100]


def pairs(d):
    return [(t, make(t, d), d[t][0], d[t+HOUR][0]) for t in sorted(d)
            if t-HOUR in d and t+HOUR in d and (t-HOUR).date() == (t+HOUR).date()]


def fit(rows, k, alpha):
    xs = [[1.0, *row[1][:k]] for row in rows]
    ys = [row[3]-row[2] for row in rows]
    n=k+1
    A=[[sum(x[i]*x[j] for x in xs) + (alpha if i==j and i else 0)
        for j in range(n)] + [sum(x[i]*y for x,y in zip(xs,ys))] for i in range(n)]
    for i in range(n):
        pivot=max(range(i,n), key=lambda r:abs(A[r][i]));A[i],A[pivot]=A[pivot],A[i]
        f=A[i][i]
        A[i]=[q/f for q in A[i]]
        for r in range(n):
            if r!=i:
                f=A[r][i]; A[r]=[x-f*y for x,y in zip(A[r],A[i])]
    return [round(row[-1],12) for row in A]


def validate(w):
    if w.get("schema") != "thermolite.model.v1":
        raise ValueError("unrecognized model")
    c=w.get("coefficients")
    if not isinstance(c,list) or len(c) not in (2,5) or w.get("features") != list(FEATURES[:len(c)-1]):
        raise ValueError("invalid coefficients/features")
    for u in c:
        if type(u) not in (int,float):
            raise ValueError("invalid coefficient")
        num(u,-20,20)
    ranges=w.get("fit_support")
    if not isinstance(ranges,list) or len(ranges)!=4 or any(
        not isinstance(r,list) or len(r)!=2 or any(type(a) not in (int,float) or not math.isfinite(a) for a in r) or r[0]>r[1]
        for r in ranges):
        raise ValueError("invalid support limits")
    return w


def delta(coef, features):
    return coef[0]+sum(a*b for a,b in zip(coef[1:],features))


def mae(rows, f):
    return round(sum(abs(cur+f(xs)-actual) for _,xs,cur,actual in rows)/len(rows),9)


def forecast(d,w,source_hash,weights_hash):
    w=validate(w); samples=[]
    for t in sorted(d):
        if t-HOUR not in d:
            samples.append({"origin_utc":timestamp(t),"status":"missing_exact_previous_hour"})
            continue
        if (t-HOUR).date() != (t+HOUR).date():
            samples.append({"origin_utc":timestamp(t),"status":"outside_same_day_validation"})
            continue
        xs=make(t,d); now=d[t][0]
        sample={"origin_utc":timestamp(t),"target_utc":timestamp(t+HOUR),"persistence_c":now,"drift_c":round(now+xs[0],6)}
        if not all(lo<=x<=hi for x,(lo,hi) in zip(xs,w["fit_support"])):
            sample.update(status="outside_fit_support",estimate_c=None)
        elif w["use_model"]:
            sample.update(status="model",estimate_c=round(now+delta(w["coefficients"],xs),6))
        else:
            sample.update(status="persistence_selected_on_development",estimate_c=now)
        samples.append(sample)
    return {"schema":"thermolite.forecast.v1","input_sha256":source_hash,"weights_sha256":weights_hash,
            "attribution":OWNER,"samples":samples}


def reconcile(expected, saved, d):
    if expected != saved:
        raise ValueError("forecast receipt differs from exact input-and-weights replay")
    rows=[]
    for row in expected["samples"]:
        if "target_utc" not in row:
            continue
        t=timeparse(row["target_utc"])
        obs=d.get(t)
        est=row["estimate_c"]
        rows.append({**row,"measured_c":None if obs is None else obs,
                     "signed_estimate_minus_measured_c":None if obs is None or est is None else round(est-obs,6),
                     "signed_drift_minus_measured_c":None if obs is None else round(row["drift_c"]-obs,6)})
    return {"schema":"thermolite.reconciliation.v1","forecast_sha256":digest(render(saved).encode()),
            "records":rows,"attribution":OWNER}


def outcomes(b):
    rows = csv.DictReader(io.StringIO(b.decode("utf-8-sig")), strict=True)
    if rows.fieldnames != ["time_utc","measured_c"]:
        raise ValueError("invalid outcomes fields")
    d={}
    for row in rows:
        if None in row or row["measured_c"] is None or len(d)>=LIMIT:
            raise ValueError("invalid or over-limit outcomes")
        t=timeparse(row["time_utc"])
        if t in d:
            raise ValueError("duplicate outcomes timestamp")
        d[t]=num(row["measured_c"],-60,80)
    return d


def serialize_csv(d):
    s=io.StringIO()
    out=csv.writer(s,lineterminator="\n");out.writerow(IDS)
    for t,v in sorted(d.items()):
        out.writerow([timestamp(t),*v])
    return s.getvalue().encode()


def train(zpath,out):
    z=zpath.read_bytes()
    a,b=source(z)
    if set(a)&set(b):
        raise ValueError("source cohorts overlap")
    days=sorted(set(t.date() for t in a));cut=days[max(1,len(days)*3//4)]
    aa=pairs(a);fit_rows=[r for r in aa if r[0].date()<cut];dev=[r for r in aa if r[0].date()>=cut];test=pairs(b)
    if min(map(len,(fit_rows,dev,test)))<30 or max(a)>=min(b):
        raise ValueError("source study has insufficient nonoverlapping chronological cohorts")
    candidates=[(k,lam,fit(fit_rows,k,lam)) for k in (1,4) for lam in (1,25,100)]
    cv=[(mae(dev,lambda x:delta(coeff,x)), k, lam, coeff) for k,lam,coeff in candidates]
    score,k,lam,c=min(cv, key=lambda v:v[:3])
    ranges=[[min(r[1][i] for r in fit_rows),max(r[1][i] for r in fit_rows)] for i in range(4)]
    persist=lambda x:0.0
    drift=lambda x:x[0]
    use=score<mae(dev,persist)
    w=validate({"schema":"thermolite.model.v1","coefficients":c,"features":list(FEATURES[:k]),
        "fit_support":ranges,"use_model":use,"attribution":OWNER})
    supported=[r for r in test if all(lo<=x<=hi for x,(lo,hi) in zip(r[1],ranges))]
    if not supported:
        raise ValueError("no supported held-out observations")
    h={"rows":len(supported),"available":len(test),"model_mae_c":mae(supported,lambda x:delta(c,x)),
       "persistence_mae_c":mae(supported,persist),"drift_mae_c":mae(supported,drift)}
    ev={"attribution":OWNER,"source_sha256":digest(z),"fit_count":len(fit_rows),"development_count":len(dev),
        "first_development_day":cut.isoformat(),"test":h,"first_test_day":min(b).date().isoformat(),
        "last_test_day":max(b).date().isoformat(),"selected_ridge":lam,"development_model_mae_c":score,
        "development_persistence_mae_c":mae(dev,persist),"default":"model" if use else "persistence",
        "heldout_sha256":digest(render([[timestamp(t),xs,cur,y] for t,xs,cur,y in supported]).encode())}
    out.mkdir(parents=True,exist_ok=True)
    wb=render(w).encode()
    (out/"weights.json").write_bytes(wb);(out/"evaluation.json").write_text(render(ev))
    day=supported[0][0].date()
    bd={t:r for t,r in b.items() if t.date()==day and 9<=t.hour<14}
    cb=serialize_csv(bd);d=read_csv(cb);f=forecast(d,w,digest(cb),digest(wb))
    (out/"example.csv").write_bytes(cb);(out/"example-result.json").write_text(render(f))
    result = "time_utc,measured_c\n" + "".join(f"{timestamp(t)},{v[0]}\n" for t,v in sorted(b.items()) if t.date()==day and 10<=t.hour<15)
    (out/"example-outcomes.csv").write_text(result)
    (out/"example-reconciliation.json").write_text(render({**reconcile(f,f,outcomes(result.encode())),"outcomes_sha256":digest(result.encode())}))


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("forecast","reconcile"):
        a=s.add_parser(k);a.add_argument("input",type=Path)
        a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="reconcile": a.add_argument("receipt",type=Path);a.add_argument("outcomes",type=Path)
    a=s.add_parser("train");a.add_argument("archive",type=Path);a.add_argument("output",type=Path)
    a=p.parse_args(argv)
    try:
        if a.cmd=="train":
            train(a.archive,a.output);return 0
        data=a.input.read_bytes();wb=a.weights.read_bytes()
        if len(data)>2_000_000 or len(wb)>32768:
            raise ValueError("input byte limit exceeded")
        d=read_csv(data);f=forecast(d,json.loads(wb),digest(data),digest(wb))
        if a.cmd=="reconcile":
            rb=a.receipt.read_bytes();ob=a.outcomes.read_bytes()
            if len(rb)>10_000_000 or len(ob)>2_000_000:
                raise ValueError("receipt or outcomes exceeds byte limit")
            f=reconcile(f,json.loads(rb),outcomes(ob))
            f["outcomes_sha256"]=digest(ob)
        print(render(f),end="")
        return 0
    except (ValueError,OSError,TypeError,csv.Error,zipfile.BadZipFile,KeyError) as ex:
        print(f"thermolite: {ex}",file=sys.stderr);return 2


if __name__=="__main__":
    raise SystemExit(main())
