"""SuiteMill: exact, manifest-controlled numeric regression tests and evidence receipts."""
import argparse
from collections import Counter,defaultdict
import csv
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
SRC="winequality-white.csv"
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
HASH=re.compile(r"[a-f0-9]{64}")
FIELD=("residual sugar","alcohol","fixed acidity","chlorides","total sulfur dioxide")
BOUNDS=((0,100),(0,30),(0,30),(0,2),(0,1000))

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def data(p,n):
    if p.stat().st_size>n:raise ValueError("artifact exceeds byte limit")
    return p.read_bytes()
def parse(b):
    def uniq(a):
        d={}
        for k,v in a:
            if k in d:raise ValueError("duplicate JSON key")
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=uniq)
def val(x,a,b):
    if type(x) not in (int,float) or not a<=x<=b:raise ValueError("numeric range/shape mismatch")
    return float(x)
def vec(x):
    if type(x)!=dict or set(x)!=set(FIELD):raise ValueError("exact five numeric feature names required")
    return [val(x[k],a,b) for k,(a,b) in zip(FIELD,BOUNDS)]

def source(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        i=[i for i in z.infolist() if i.filename.split("/")[-1]==SRC]
        if len(i)!=1 or i[0].file_size>1500000:raise ValueError("expected one official white laboratory table")
        f=csv.DictReader(io.StringIO(z.read(i[0]).decode("utf-8-sig")),delimiter=";",strict=True)
        if not set((*FIELD,"density"))<=set(f.fieldnames or ()):raise ValueError("unexpected laboratory columns")
        v=[]
        for r in f:
            if not r or all(x in (None,"") for x in r.values()):continue
            d={k:float(r[k]) for k in FIELD};y=val(float(r["density"]),.85,1.2);x=vec(d)
            v.append((x,y))
    if len(v)<4000:raise ValueError("incomplete real laboratory table")
    return v
def split(rows):
    groups=defaultdict(list)
    for r in rows:groups[sha(dump(r[0]).encode())].append(r)
    t={};dup=0
    for h,r in groups.items():
        # Collapse identical measurements; conflicting outcome groups are omitted entirely.
        if len({x[1] for x in r})==1:
            t[h]=r[0];dup+=len(r)-1
        else:dup+=len(r)
    sets=([],[],[])
    for h,r in sorted(t.items()):
        i=int(sha(("suitemill:v1:"+h).encode())[:8],16)%10
        sets[0 if i<6 else (1 if i<8 else 2)].append(r)
    return sets,dup

def transform(x,kind):
    s,a,f,c,t=x
    if kind=="alcohol":return [a]
    if kind=="sugar":return [s]
    if kind=="linear":return x
    if kind=="interactions":return [*x,s*a,s*s,a*a,c*t]
    raise ValueError("unknown feature basis")
def fit(rows,kind,penalty):
    raw=[transform(x,kind) for x,y in rows];n=len(raw[0]);mu=[statistics.fmean(v[i] for v in raw) for i in range(n)]
    scale=[max(1e-9,statistics.pstdev(v[i] for v in raw)) for i in range(n)]
    X=[[1.,*[(x-a)/b for x,a,b in zip(v,mu,scale)]] for v in raw];Y=[1000*(y-1) for x,y in rows];n+=1
    Z=[[math.fsum(x[i]*x[j] for x in X)+(penalty if i==j and i else 0) for j in range(n)]
       +[math.fsum(x[i]*y for x,y in zip(X,Y))] for i in range(n)]
    for i in range(n):
        k=max(range(i,n),key=lambda j:abs(Z[j][i]));Z[i],Z[k]=Z[k],Z[i];q=Z[i][i];Z[i]=[x/q for x in Z[i]]
        for k in range(n):
            if k!=i:
                q=Z[k][i];Z[k]=[a-q*b for a,b in zip(Z[k],Z[i])]
    return {"form":kind,"means":[round(x,11) for x in mu],"scales":[round(x,11) for x in scale],"weights":[round(r[-1],11) for r in Z]}

def model(m,x):
    t=transform(x,m["form"]);c=m["weights"]
    return round(1+(c[0]+math.fsum(a*(q-u)/s for a,q,u,s in zip(c[1:],t,m["means"],m["scales"])))/1000,9)
def check_weights(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","chosen","alcohol_only","sugar_only"} or w["schema"]!="suitemill.regression.v1":
        raise ValueError("invalid weights schema")
    for k in ("chosen","alcohol_only","sugar_only"):
        m=w[k]
        if not isinstance(m,dict) or set(m)!={"form","means","scales","weights"}:raise ValueError("invalid model basis")
        n=len(transform([0.,0.,0.,0.,0.],m["form"]))
        for field,l in (("means",n),("scales",n),("weights",n+1)):
            p=m[field]
            if not isinstance(p,list) or len(p)!=l:raise ValueError("invalid coefficient dimensions")
            for t in p:val(t,1e-9 if field=="scales" else -1e6,1e6)
    return w

def predict(ib,wb):
    d=parse(ib);w=check_weights(parse(wb));out=[];seen=set()
    if not isinstance(d,list) or not 1<=len(d)<=5000:raise ValueError("expected one to five thousand records")
    for r in d:
        if not isinstance(r,dict) or set(r)!={"id","measurements"} or not isinstance(r["id"],str) or not KEY.fullmatch(r["id"]) or r["id"] in seen:
            raise ValueError("invalid or duplicate model case ID")
        x=vec(r["measurements"]); seen.add(r["id"])
        out.append({"id":r["id"],"prediction":model(w["chosen"],x)})
    return {"schema":"suitemill.predictions.v1","attribution":OWNER,"input_sha256":sha(ib),"weights_sha256":sha(wb),"records":out}

def run(suiteb,predb):
    m=parse(suiteb);q=parse(predb)
    if not isinstance(m,dict) or set(m)!={"schema","suite_id","input_sha256","cases","requirements"} or m["schema"]!="suitemill.suite.v1" or not isinstance(m["suite_id"],str) or not KEY.fullmatch(m["suite_id"]):
        raise ValueError("invalid case-manifest format")
    if not isinstance(q,dict) or set(q)!={"schema","attribution","input_sha256","weights_sha256","records"} or q["schema"]!="suitemill.predictions.v1":raise ValueError("invalid prediction structure")
    if not isinstance(m["input_sha256"],str) or not HASH.fullmatch(m["input_sha256"]) or q["input_sha256"]!=m["input_sha256"] or not isinstance(q["weights_sha256"],str) or not HASH.fullmatch(q["weights_sha256"]):
        raise ValueError("suite/prediction input anchor mismatch")
    req=m["requirements"];ca=m["cases"]
    if not isinstance(ca,list) or not 1<=len(ca)<=5000 or not isinstance(req,dict) or not 1<=len(req)<=100:
        raise ValueError("invalid cases or group requirements")
    y={};z={}
    for r in ca:
        if not isinstance(r,dict) or set(r)!={"id","group","expected","tolerance"} or not isinstance(r["id"],str) or not KEY.fullmatch(r["id"]) or r["id"] in y or not isinstance(r["group"],str) or not KEY.fullmatch(r["group"]) or r["group"] not in req:
            raise ValueError("invalid/duplicate case ID or undeclared group")
        y[r["id"]]=(r["group"],val(r["expected"],-1e9,1e9),val(r["tolerance"],0,1e6))
    if not isinstance(q["records"],list) or len(q["records"])!=len(y):
        raise ValueError("test prediction count does not match declared cases")
    for r in q["records"]:
        if not isinstance(r,dict) or set(r)!={"id","prediction"} or not isinstance(r["id"],str) or not KEY.fullmatch(r["id"]) or r["id"] in z:
            raise ValueError("invalid or duplicate prediction ID")
        z[r["id"]]=val(r["prediction"],-1e9,1e9)
    if set(y)!=set(z):raise ValueError("missing or unexpected prediction ID")
    groups=defaultdict(list);cases=[]
    for i in sorted(y):
        g,a,tol=y[i];p=z[i];err=round(abs(p-a),12);success=err<=tol
        groups[g].append((err,success));cases.append({"id":i,"group":g,"absolute_error":err,"within_tolerance":success})
    gates={}
    for g,o in sorted(req.items()):
        if not isinstance(g,str) or not KEY.fullmatch(g) or not isinstance(o,dict) or set(o)!={"minimum_cases","required_pass_fraction","mae_limit"} or type(o["minimum_cases"])!=int or not 1<=o["minimum_cases"]<=5000:
            raise ValueError("invalid group review gate")
        required=val(o["required_pass_fraction"],0,1);limit=val(o["mae_limit"],0,1e6)
        items=groups[g];n=len(items);passed=sum(b for _,b in items);mae=round(statistics.fmean(x for x,b in items),12) if n else None
        fail=(["insufficient_cases"] if n<o["minimum_cases"] else [])+(["pass_fraction_low"] if not n or passed/n<required else [])+(["mae_exceeded"] if mae is None or mae>limit else [])
        gates[g]={"cases":n,"passing":passed,"mean_absolute_error":mae,"conditions":fail}
    return {"schema":"suitemill.run.v1","attribution":OWNER,"suite_id":m["suite_id"],"manifest_sha256":sha(suiteb),
            "predictions_sha256":sha(predb),"weights_sha256":q["weights_sha256"],"groups":gates,"cases":cases,
            "status":"fail" if any(r["conditions"] for r in gates.values()) else "pass"}

def check(m,p,r):
    v=run(m,p)
    if v!=parse(r):raise ValueError("result does not match manifest and exact predictions")
    return {"schema":"suitemill.verify.v1","attribution":OWNER,"run_sha256":sha(r),"manifest_sha256":sha(m),
            "status":v["status"],"verified":"exact_semantic_replay"}

def train(blob,out):
    rows=source(blob);(tr,dv,test),removed=split(rows)
    a=fit(tr,"alcohol",.1);s=fit(tr,"sugar",.1);opts=[(k,p,fit(tr,k,p)) for k in ("linear","interactions") for p in (.01,.1,1.,10.)]
    mae=lambda rows,m:round(statistics.fmean(abs(model(m,x)-y) for x,y in rows),12)
    n,q,m=min(opts,key=lambda r:(mae(dv,r[2]),r[:2]));w=check_weights({"schema":"suitemill.regression.v1","attribution":OWNER,"chosen":m,"alcohol_only":a,"sugar_only":s})
    wb=dump(w).encode()
    blocks=[{"id":f"case-{i+1:04d}","measurements":dict(zip(FIELD,x))} for i,(x,y) in enumerate(test)]
    ib=dump(blocks).encode();pb=dump(predict(ib,wb)).encode()
    names=("sugar_below_four","sugar_four_to_ten","sugar_above_ten")
    # Fixed public demonstration thresholds are process checks, not analytical compliance limits.
    nme=lambda x:names[0] if x<4 else (names[1] if x<=10 else names[2])
    ms={"schema":"suitemill.suite.v1","suite_id":"white-lab-holdout","input_sha256":sha(ib),
        "cases":[{"id":b["id"],"group":nme(x[0]),"expected":y,"tolerance":.0015} for b,(x,y) in zip(blocks,test)],
        "requirements":{g:{"minimum_cases":50,"required_pass_fraction":.75,"mae_limit":.001} for g in names}}
    mb=dump(ms).encode();rb=dump(run(mb,pb)).encode()
    ev={"attribution":OWNER,"source_sha256":sha(blob),"source_rows":len(rows),"duplicates_or_conflicting_inputs_removed":removed,
        "fit_count":len(tr),"development_count":len(dv),"heldout_count":len(test),"holdout_sha256":sha(dump(test).encode()),
        "selected_form":n,"selected_penalty":q,"test_mae":{"fitted":mae(test,m),"alcohol_only":mae(test,a),"sugar_only":mae(test,s)},
        "suite_groups":parse(rb)["groups"],"suite_status":parse(rb)["status"],
        "training_sugar_group_counts":dict(Counter(nme(x[0]) for x,y in tr))}
    out.mkdir(parents=True,exist_ok=True)
    for f,b in (("weights.json",wb),("evaluation.json",dump(ev).encode()),("example.json",ib),
               ("example-predictions.json",pb),("example-suite.json",mb),("example-result.json",rb),
               ("example-verify.json",dump(check(mb,pb,rb)).encode())):(out/f).write_bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("train");a.add_argument("archive",type=Path);a.add_argument("output",type=Path)
    a=s.add_parser("predict");a.add_argument("input",type=Path);a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
    for name in ("run","verify"):
        a=s.add_parser(name);a.add_argument("suite",type=Path);a.add_argument("predictions",type=Path)
        if name=="verify":a.add_argument("result",type=Path)
        else:a.add_argument("--require-pass",action="store_true")
    a=p.parse_args()
    try:
        if a.cmd=="train":train(data(a.archive,2_000_000),a.output);return 0
        if a.cmd=="predict":r=predict(data(a.input,5_000_000),data(a.weights,150000))
        else:
            m=data(a.suite,4_000_000);q=data(a.predictions,4_000_000)
            r=run(m,q) if a.cmd=="run" else check(m,q,data(a.result,4_000_000))
        print(dump(r),end="")
        return 3 if a.cmd=="run" and a.require_pass and r["status"]=="fail" else 0
    except (ValueError,TypeError,KeyError,OSError,csv.Error,zipfile.BadZipFile) as e:
        print(f"suitemill: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
