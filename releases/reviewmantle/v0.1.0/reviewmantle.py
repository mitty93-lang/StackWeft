"""ReviewMantle: exact evidence dossiers and human decision receipts for numeric model output."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DATE=re.compile(r"(\d{4})-(0[1-9]|1[0-2])")
REVIEW_ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
DISPOSITIONS={"accept","hold","reject"}
REASONS={"supported_by_observation","needs_source_review","outside_tolerance","insufficient_context","needs_second_review"}

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def get(p,n):
    if p.stat().st_size>n:raise ValueError("input exceeds byte bound")
    return p.read_bytes()
def parse(b):
    def unique(a):
        r={}
        for k,v in a:
            if k in r:raise ValueError("duplicate JSON key")
            r[k]=v
        return r
    return json.loads(b,object_pairs_hook=unique)
def date(x):
    q=DATE.fullmatch(x) if isinstance(x,str) else None
    if not q or not 1800<=int(q[1])<=2199:raise ValueError("month must be YYYY-MM")
    return int(q[1])*12+int(q[2])-1
def iso(i):return f"{i//12:04d}-{i%12+1:02d}"
def val(x,a,b):
    if type(x) not in (int,float) or not a<=x<=b:raise ValueError("non-finite or out-of-range value")
    return float(x)

def source(blob):
    d={};ignored=0
    for line in blob.decode("utf-8-sig").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):continue
        a=line.split()
        if len(a)<8:raise ValueError("unexpected original 8-column record")
        y=int(a[0]);m=int(a[1]);n=float(a[5]);x=float(a[3])
        if m<1 or m>12 or not 1900<=y<=2100:raise ValueError("invalid source date")
        if y>=2022:continue
        if n<=0 or x<=0 or float(a[6])<0 or float(a[7])<0:ignored+=1;continue
        k=12*y+m-1
        if k in d:raise ValueError("duplicate official month observed")
        d[k]={"ppm":val(x,200,800),"observed_days":int(n)}
    if len(d)<360:raise ValueError("insufficient original confirmed measured months")
    return d,ignored

def hist(b):
    d=parse(b)
    if not isinstance(d,dict) or not 1<=len(d)<=4000:raise ValueError("invalid monthly data object")
    a={}
    for k,v in d.items():
        i=date(k)
        if not isinstance(v,dict) or set(v)!={"ppm","observed_days"} or type(v["observed_days"])!=int or not 1<=v["observed_days"]<=31:
            raise ValueError("each record needs a measured month and day count")
        a[i]={"ppm":val(v["ppm"],200,800),"observed_days":v["observed_days"]}
    return a

def features(i,d,kind):
    x=[d[i-z]["ppm"]-d[i-z-12]["ppm"] for z in (1,2,3)]
    if kind=="growth":return x
    if kind=="season":
        a=(i%12)*math.tau/12
        return [*x,math.sin(a),math.cos(a)]
    raise ValueError("unknown model basis")
def supported(i,d):
    return all(i-k in d and d[i-k]["observed_days"]>=10 for k in (1,2,3,12,13,14,15))
def ridge(rows,d,kind,p):
    X=[[1.,*features(i,d,kind)] for i in rows];Y=[d[i]["ppm"]-d[i-12]["ppm"] for i in rows];n=len(X[0])
    a=[[math.fsum(x[i]*x[j] for x in X)+(p if i==j and i else 0) for j in range(n)]
       +[math.fsum(x[i]*y for x,y in zip(X,Y))] for i in range(n)]
    for i in range(n):
        j=max(range(i,n),key=lambda k:abs(a[k][i]));a[i],a[j]=a[j],a[i]
        f=a[i][i];a[i]=[v/f for v in a[i]]
        for j in range(n):
            if j!=i:
                z=a[j][i];a[j]=[u-z*v for u,v in zip(a[j],a[i])]
    return {"basis":kind,"coefficients":[round(r[-1],12) for r in a]}
def predict(m,i,d):
    w=m["coefficients"];x=features(i,d,m["basis"])
    return round(d[i-12]["ppm"]+w[0]+math.fsum(a*b for a,b in zip(w[1:],x)),9)
def previous_growth(i,d):return d[i-12]["ppm"]+statistics.fmean(features(i,d,"growth"))

def weights(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","fit","training_residual_tolerance_ppm","source_sha256"} or w["schema"]!="reviewmantle.model.v1":
        raise ValueError("invalid model release schema")
    m=w["fit"];n=4 if m.get("basis")=="growth" else 6 if m.get("basis")=="season" else 0
    if not n or not isinstance(m.get("coefficients"),list) or len(m["coefficients"])!=n:raise ValueError("invalid fit dimensions")
    for a in m["coefficients"]:val(a,-20,20)
    val(w["training_residual_tolerance_ppm"],0,20)
    return w

def dossier(ib,wb,first,last):
    d=hist(ib);w=weights(parse(wb));a=date(first);b=date(last)
    if a>b or (b-a)>600:raise ValueError("invalid review range")
    rows=[]
    for i in range(a,b+1):
        o=d.get(i)
        if not supported(i,d):
            rows.append({"month":iso(i),"estimate_ppm":None,"measured":o,"conditions":["incomplete_measured_history"]});continue
        m=predict(w["fit"],i,d);base=round(previous_growth(i,d),9);past=d[i-12]["ppm"]
        flags=[]
        r=None
        if o is None:flags.append("missing_observation")
        else:
            if o["observed_days"]<10:flags.append("limited_observed_days")
            r=round(m-o["ppm"],9)
            if abs(r)>w["training_residual_tolerance_ppm"]:flags.append("outside_fit_residual_band")
        rows.append({"month":iso(i),"estimate_ppm":m,"previous_year_ppm":past,"recent_growth_reference_ppm":base,
                     "measured":o,"signed_model_minus_observation_ppm":r,"conditions":flags})
    return {"schema":"reviewmantle.dossier.v1","attribution":OWNER,"first_month":first,"last_month":last,
            "input_sha256":sha(ib),"weights_sha256":sha(wb),"fit_residual_reference_ppm":w["training_residual_tolerance_ppm"],"rows":rows}

def adjudicate(ib,wb,db,cb):
    d=parse(db)
    if d!=dossier(ib,wb,d["first_month"],d["last_month"]):raise ValueError("dossier differs from exact input/model replay")
    c=parse(cb)
    if not isinstance(c,dict) or set(c)!={"dossier_sha256","reviewer_label","decisions"} or c["dossier_sha256"]!=sha(db) or not isinstance(c["reviewer_label"],str) or not REVIEW_ID.fullmatch(c["reviewer_label"]) or not isinstance(c["decisions"],dict):
        raise ValueError("invalid reviewer label, decisions or exact dossier fingerprint")
    ids={x["month"] for x in d["rows"]};decisions=c["decisions"]
    if set(decisions)!=ids:raise ValueError("every dossier record needs an explicit decision")
    result=[]
    for r in d["rows"]:
        v=decisions[r["month"]]
        if not isinstance(v,dict) or set(v)!={"action","reason"} or not isinstance(v["action"],str) or not isinstance(v["reason"],str) or v["action"] not in DISPOSITIONS or v["reason"] not in REASONS:
            raise ValueError("unrecognized decision action/reason")
        if v["action"]=="accept" and v["reason"]!="supported_by_observation":raise ValueError("acceptance reason must match the measured evidence")
        if v["action"]=="accept" and (r["estimate_ppm"] is None or r["measured"] is None or r["conditions"]):
            raise ValueError("unresolved evidence cannot be accepted; hold or reject")
        result.append({"month":r["month"],"action":v["action"],"reason":v["reason"],"model_conditions":r["conditions"]})
    return {"schema":"reviewmantle.review.v1","attribution":OWNER,"reviewer_label":c["reviewer_label"],
           "dossier_sha256":sha(db),"decisions_sha256":sha(cb),"rows":result}

def train(blob,out):
    d,ign=source(blob);r=[i for i,v in sorted(d.items()) if supported(i,d) and v["observed_days"]>=10]
    tr=[i for i in r if i//12<=1995];dev=[i for i in r if 1996<=i//12<=2005];test=[i for i in r if 2006<=i//12<=2021]
    if min(len(tr),len(dev),len(test))<75:raise ValueError("incomplete stable measured-data cohorts")
    mae=lambda rows,f:round(statistics.fmean(abs(f(i)-d[i]["ppm"]) for i in rows),10)
    candidates=[(k,p,ridge(tr,d,k,p)) for k in ("growth","season") for p in (.01,.1,1.,10.)]
    kind,p,m=min(candidates,key=lambda v:(mae(dev,lambda i:predict(v[2],i,d)),v[:2]))
    fit_err=sorted(abs(predict(m,i,d)-d[i]["ppm"]) for i in tr)
    tol=round(fit_err[math.ceil(.90*len(fit_err))-1],9)
    wb=dump(weights({"schema":"reviewmantle.model.v1","attribution":OWNER,"fit":m,"training_residual_tolerance_ppm":tol,
                    "source_sha256":sha(blob)})).encode()
    e={"attribution":OWNER,"source_sha256":sha(blob),"historical_measured_count":len(d),"historical_excluded_missing_or_nonpositive_days":ign,
       "fit_count":len(tr),"development_count":len(dev),"heldout_count":len(test),"test_first":iso(test[0]),"test_last":iso(test[-1]),
       "test_sha256":sha(dump([[iso(i),d[i]] for i in test]).encode()),"selected_basis":kind,"selected_penalty":p,
       "test_mae_ppm":{"fit":mae(test,lambda i:predict(m,i,d)),"prior_year":mae(test,lambda i:d[i-12]["ppm"]),
                       "recent_growth":mae(test,lambda i:previous_growth(i,d)),"persistence":mae(test,lambda i:d[i-1]["ppm"])},
       "fit_residual_reference_ppm":tol}
    a=test[0];b=a+17
    ib=dump({iso(i):v for i,v in d.items() if a-15<=i<=b}).encode()
    db=dump(dossier(ib,wb,iso(a),iso(b))).encode()
    d0=parse(db)
    # Demonstration choices are derived explanatory UI records, not actual expert approval.
    c={"dossier_sha256":sha(db),"reviewer_label":"worked-example-only",
       "decisions":{r["month"]:{"action":"hold" if r["conditions"] else "accept",
                   "reason":"needs_source_review" if r["conditions"] else "supported_by_observation"} for r in d0["rows"]}}
    cb=dump(c).encode()
    rr=dump(adjudicate(ib,wb,db,cb)).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,b in (("weights.json",wb),("evaluation.json",dump(e).encode()),("example.json",ib),
               ("example-dossier.json",db),("example-decisions.json",cb),("example-review.json",rr)):
        (out/f).write_bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("train");a.add_argument("source",type=Path);a.add_argument("output",type=Path)
    for k in ("dossier","adjudicate"):
        a=s.add_parser(k);a.add_argument("input",type=Path);a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="dossier":a.add_argument("first");a.add_argument("last")
        else:a.add_argument("dossier",type=Path);a.add_argument("decisions",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(get(a.source,500000),a.output);return 0
        ib=get(a.input,500000);wb=get(a.weights,100000)
        r=dossier(ib,wb,a.first,a.last) if a.cmd=="dossier" else adjudicate(ib,wb,get(a.dossier,900000),get(a.decisions,900000))
        print(dump(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError) as e:
        print(f"reviewmantle: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
