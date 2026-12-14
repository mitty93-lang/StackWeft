"""RouteKeep: local deterministic routing, baseline fallback and measured outcome review."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FMT=re.compile(r"(\d{4})-(0[1-9]|1[0-2])")

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def raw(p,n):
    if p.stat().st_size>n:raise ValueError("file exceeds declared bound")
    return p.read_bytes()
def parse(b):
    def unique(items):
        o={}
        for k,v in items:
            if k in o:raise ValueError("duplicate JSON object key")
            o[k]=v
        return o
    return json.loads(b,object_pairs_hook=unique)
def idx(s):
    m=FMT.fullmatch(s) if isinstance(s,str) else None
    if not m or not 1800<=int(m[1])<=2199:raise ValueError("expected YYYY-MM observation month")
    return int(m[1])*12+int(m[2])-1
def month(i):return f"{i//12:04d}-{i%12+1:02d}"
def num(x,a=-8,b=8):
    if type(x) not in (int,float) or not a<=x<=b:raise ValueError("measurement out of numeric range")
    return float(x)

def source(b):
    lines=b.decode("ascii").splitlines()
    first,last=map(int,lines[0].split())
    if not 1900<=first<=1950 or not 2024<=last<=2100 or len(lines)<=last-first+1:
        raise ValueError("unexpected official index period")
    d={}
    for n,year in enumerate(range(first,last+1),start=1):
        p=lines[n].split()
        if len(p)!=13 or int(p[0])!=year:raise ValueError("unexpected NOAA source row shape")
        for i,v in enumerate(p[1:]):
            x=float(v)
            if x>-8:
                d[year*12+i]=num(x)
    return d

def feature(i,rs,mode):
    x=rs[i];prev=rs[i-1];prior=rs[i-2];a=(i%12)*math.tau/12
    if mode=="ar":return [x,x-prev,prev-prior]
    if mode=="season":return [x,x-prev,prev-prior,math.sin(a),math.cos(a),x*math.sin(a),x*math.cos(a)]
    raise ValueError("unknown model mode")
def fit(rows,rs,kind,p):
    xs=[[1.,*feature(i,rs,kind)] for i in rows];y=[rs[i+1]-rs[i] for i in rows];n=len(xs[0])
    a=[[math.fsum(x[i]*x[j] for x in xs)+(p if i==j and i else 0) for j in range(n)]
       +[math.fsum(x[i]*v for x,v in zip(xs,y))] for i in range(n)]
    for i in range(n):
        k=max(range(i,n),key=lambda j:abs(a[j][i]));a[i],a[k]=a[k],a[i];f=a[i][i];a[i]=[x/f for x in a[i]]
        for k in range(n):
            if k!=i:
                q=a[k][i];a[k]=[b-q*c for b,c in zip(a[k],a[i])]
    return {"mode":kind,"coef":[round(r[-1],12) for r in a]}
def m_pred(c,i,rs):
    w=c["coef"];v=feature(i,rs,c["mode"])
    return min(8.,max(-8.,rs[i]+w[0]+math.fsum(a*b for a,b in zip(w[1:],v))))
def validate(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","model","fit_bounds","monthly_reference","development_route"} or w["schema"]!="routekeep.model.v1":
        raise ValueError("invalid route weights")
    m=w["model"]
    if not isinstance(m,dict) or set(m)!={"mode","coef"} or m["mode"] not in ("ar","season") or not isinstance(m["coef"],list) or len(m["coef"])!=(4 if m["mode"]=="ar" else 8):
        raise ValueError("invalid fitted model")
    for a in m["coef"]:num(a,-8,8)
    r=w["monthly_reference"]
    if not isinstance(r,list) or len(r)!=12:raise ValueError("invalid seasonal reference")
    for x in r:num(x)
    q=w["fit_bounds"]
    if not isinstance(q,list) or len(q)!=len(m["coef"])-1 or any(type(z)!=list or len(z)!=2 or num(z[0],-20,20)>num(z[1],-20,20) for z in q):
        raise ValueError("invalid model support")
    if w["development_route"] not in ("model","persistence"):raise ValueError("unknown development policy")
    return w

def values(b):
    d=parse(b)
    if not isinstance(d,dict) or not 1<=len(d)<=3000:raise ValueError("expected up to 3,000 original monthly values")
    return {idx(k):num(v) for k,v in d.items()}
def select(w,rs,i,pref):
    c=w["model"];r=w["monthly_reference"][(i+1)%12];current=rs.get(i)
    base={"origin":month(i),"target":month(i+1),"seasonal_reference":r,"persistence":current,
          "model_candidate":None,"estimate":None}
    if current is None:
        if pref=="strict_current":return {**base,"route":"abstain","cause":"strict_current_month_missing"}
        return {**base,"route":"seasonal_reference","cause":"current_month_missing","estimate":r}
    if pref=="reference_only":return {**base,"route":"persistence","cause":"explicit_reference_only","estimate":current}
    if not all(k in rs for k in (i-1,i-2)):
        return {**base,"route":"persistence","cause":"missing_model_lags","estimate":current}
    x=feature(i,rs,c["mode"])
    if any(not a<=v<=b for (a,b),v in zip(w["fit_bounds"],x)):
        return {**base,"route":"persistence","cause":"outside_fit_support","estimate":current}
    m=round(m_pred(c,i,rs),9)
    if w["development_route"]=="persistence":
        return {**base,"route":"persistence","cause":"development_selected_reference","estimate":current,"model_candidate":m}
    return {**base,"route":"model","cause":"within_fit_support","estimate":m,"model_candidate":m}
def forecast(ib,wb,start,last,pref):
    d=values(ib);w=validate(parse(wb));a=idx(start);b=idx(last)
    if a>b or b-a>600 or pref not in ("model_allowed","reference_only","strict_current"):
        raise ValueError("invalid window or route policy")
    return {"schema":"routekeep.forecast.v1","attribution":OWNER,"input_sha256":sha(ib),"weights_sha256":sha(wb),
            "first_origin":start,"last_origin":last,"policy":pref,"rows":[select(w,d,i,pref) for i in range(a,b+1)]}
def review(ib,wb,rb,ob):
    r=parse(rb);accepted=forecast(ib,wb,r["first_origin"],r["last_origin"],r["policy"])
    if accepted!=r:raise ValueError("forecast disagrees with exact route receipt replay")
    observed=values(ob)
    if set(observed)-{idx(q["target"]) for q in r["rows"]}:raise ValueError("extraneous outcome month")
    x=[]
    for row in r["rows"]:
        y=observed.get(idx(row["target"]));e=row["estimate"]
        x.append({**row,"measured":y,"signed_error":None if y is None or e is None else round(e-y,9)})
    return {"schema":"routekeep.review.v1","attribution":OWNER,"forecast_sha256":sha(rb),"outcome_sha256":sha(ob),"rows":x}

def train(blob,out):
    d=source(blob);origins=[i for i in sorted(d) if 1948<=i//12<=2024 and (i+1)//12<=2024 and all(x in d for x in (i-2,i-1,i,i+1))]
    tr=[i for i in origins if (i+1)//12<=1989];dv=[i for i in origins if 1990<=(i+1)//12<=2006]
    test=[i for i in origins if 2007<=(i+1)//12<=2024]
    if min(len(tr),len(dv),len(test))<150:raise ValueError("incomplete official history")
    mae=lambda ii,f:round(statistics.fmean(abs(f(i)-d[i+1]) for i in ii),10)
    ab=[(mode,p,fit(tr,d,mode,p)) for mode in ("ar","season") for p in (.01,.1,1.,10.)]
    mode,p,m=min(ab,key=lambda a:(mae(dv,lambda i:m_pred(a[2],i,d)),a[:2]))
    xyz=[feature(i,d,mode) for i in tr]
    bs=[[min(v[j] for v in xyz),max(v[j] for v in xyz)] for j in range(len(xyz[0]))]
    clim=[round(statistics.fmean(v for i,v in d.items() if i//12<=1989 and i%12==j),11) for j in range(12)]
    fit_support=lambda i:all(a<=v<=b for (a,b),v in zip(bs,feature(i,d,mode)))
    ss=[i for i in dv if fit_support(i)]
    md=mae(ss,lambda i:m_pred(m,i,d));pd=mae(ss,lambda i:d[i])
    w=validate({"schema":"routekeep.model.v1","attribution":OWNER,"model":m,"fit_bounds":bs,"monthly_reference":clim,
      "development_route":"model" if md<pd else "persistence"})
    wb=dump(w).encode()
    def chosen(i):return select(w,d,i,"model_allowed")["estimate"]
    e={"attribution":OWNER,"source_sha256":sha(blob),"fit_count":len(tr),"development_count":len(dv),
       "development_supported":len(ss),"development_model_mae_c":md,"development_persistence_mae_c":pd,
       "test_count":len(test),"first_test_target":month(test[0]+1),"last_test_target":month(test[-1]+1),
       "heldout_sha256":sha(dump([[month(i+1),d[i-2],d[i-1],d[i],d[i+1]] for i in test]).encode()),
       "test_model_or_persistence_mae_c":mae(test,chosen),"persistence_mae_c":mae(test,lambda i:d[i]),
       "drift_mae_c":mae(test,lambda i:2*d[i]-d[i-1]),"seasonal_reference_mae_c":mae(test,lambda i:clim[(i+1)%12]),
       "heldout_model_count":sum(select(w,d,i,"model_allowed")["route"]=="model" for i in test),
       "selected_form":mode,"selected_penalty":p,"development_route":w["development_route"]}
    starts=test[0];ends=starts+15
    # Replay historical policy against successive observations; omit one real input deliberately to demonstrate fallback, without inventing values.
    history={month(i):d[i] for i in range(starts-2,ends+1) if i!=starts+4}
    ib=dump(history).encode();rb=dump(forecast(ib,wb,month(starts),month(ends),"model_allowed")).encode()
    ob=dump({month(i+1):d[i+1] for i in range(starts,ends+1)}).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,b in (("weights.json",wb),("evaluation.json",dump(e).encode()),("example.json",ib),
                ("example-forecast.json",rb),("example-observations.json",ob),
                ("example-review.json",dump(review(ib,wb,rb,ob)).encode())):(out/f).write_bytes(b)

def main():
    parser=argparse.ArgumentParser(description=__doc__);s=parser.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("train");a.add_argument("noaa_file",type=Path);a.add_argument("output",type=Path)
    for k in ("forecast","review"):
        a=s.add_parser(k);a.add_argument("input",type=Path);a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="forecast":
            a.add_argument("first");a.add_argument("last");g=a.add_mutually_exclusive_group();g.add_argument("--reference-only",action="store_true");g.add_argument("--strict-current",action="store_true")
        else:a.add_argument("receipt",type=Path);a.add_argument("observations",type=Path)
    a=parser.parse_args()
    try:
        if a.cmd=="train":train(raw(a.noaa_file,250000),a.output);return 0
        ib=raw(a.input,250000);wb=raw(a.weights,120000)
        r=forecast(ib,wb,a.first,a.last,"reference_only" if a.reference_only else ("strict_current" if a.strict_current else "model_allowed")) if a.cmd=="forecast" else review(ib,wb,raw(a.receipt,1000000),raw(a.observations,200000))
        print(dump(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(f"routekeep: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
