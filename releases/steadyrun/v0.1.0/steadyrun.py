"""SteadyRun: bounded CPU inference with fully auditable affine model weights."""
import argparse
from collections import Counter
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
BOUND=10**7
FIELDS={"wheelbase_in":9,"length_in":10,"width_in":11,"height_in":12,"curb_weight_lb":13,"engine_size_cuin":16}
SIMPLE=("length_in",)
ENTRY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
FIELDS_NAME=re.compile(r"[a-z][a-z0-9_]{0,39}")
SCHEMA="steadyrun.affine.v1"

def dmp(o):return json.dumps(o,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+"\n"
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p,m):
    if p.stat().st_size>m: raise ValueError("file exceeds configured byte bound")
    return p.read_bytes()
def parse(b):
    def nodup(seq):
        d={}
        for k,v in seq:
            if k in d: raise ValueError(f"duplicate key: {k}")
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=nodup)
def isnum(x):
    return type(x) in (float,int) and -BOUND<=x<=BOUND
def valid(m):
    if not isinstance(m,dict) or set(m)!={"schema","attribution","fields","classes","matrix","bias"} or m["schema"]!=SCHEMA:
        raise ValueError("invalid affine model format")
    n=m["fields"];c=m["classes"]
    if not isinstance(n,list) or not 1<=len(n)<=128 or any(not isinstance(x,str) or not FIELDS_NAME.fullmatch(x) for x in n) or len(set(n))!=len(n):
        raise ValueError("invalid unique feature names")
    if not isinstance(c,list) or not 2<=len(c)<=32 or any(not isinstance(x,str) or not ENTRY.fullmatch(x) for x in c) or len(set(c))!=len(c):
        raise ValueError("invalid unique class IDs")
    w=m["matrix"];b=m["bias"]
    if not isinstance(w,list) or len(w)!=len(c) or any(not isinstance(r,list) or len(r)!=len(n) or not all(isnum(x) for x in r) for r in w) or not isinstance(b,list) or len(b)!=len(c) or not all(isnum(x) for x in b):
        raise ValueError("invalid or unbounded affine coefficients")
    if not isinstance(m["attribution"],str) or not 1<=len(m["attribution"])<=240:
        raise ValueError("missing model attribution")
    return m

def classify(m,x):
    vals=[x[k] for k in m["fields"]]
    scores=[round(b+math.fsum(a*v for a,v in zip(w,vals)),10) for b,w in zip(m["bias"],m["matrix"])]
    return sorted(zip(m["classes"],scores),key=lambda row:(-row[1],row[0]))

def run(ib,wb,budget):
    m=valid(parse(wb)); data=parse(ib)
    if not isinstance(data,list) or not 1<=len(data)<=10000:
        raise ValueError("batch must contain 1–10,000 rows")
    count=len(data)*len(m["fields"])*len(m["classes"])
    if type(budget)!=int or not 1<=budget<=50_000_000 or count>budget:
        raise ValueError("declared dot-product budget exceeded or invalid")
    seen=set(); out=[]; required=set(m["fields"])
    for i in data:
        if not isinstance(i,dict) or set(i)!={"id","features"} or not isinstance(i["id"],str) or not ENTRY.fullmatch(i["id"]) or i["id"] in seen or not isinstance(i["features"],dict) or set(i["features"])!=required or not all(isnum(x) for x in i["features"].values()):
            raise ValueError("duplicate/invalid row ID or numeric feature contract")
        seen.add(i["id"]);s=classify(m,i["features"])
        out.append({"id":i["id"],"class":s[0][0],"scores":dict(s),"margin":round(s[0][1]-s[1][1],10)})
    return {"schema":"steadyrun.receipt.v1","input_sha256":sha(ib),"weights_sha256":sha(wb),"attribution":OWNER,
            "model_attribution":m["attribution"],"dot_products":{"terms":count,"budget":budget},"predictions":out}

def check(ib,wb,rb):
    old=parse(rb)
    if not isinstance(old,dict) or not isinstance(old.get("dot_products"),dict):
        raise ValueError("invalid receipt")
    derived=run(ib,wb,old["dot_products"].get("budget"))
    if derived!=old:
        raise ValueError("batch receipt differs from exact input and model replay")
    return {"schema":"steadyrun.exact-check.v1","receipt_sha256":sha(rb),
            "weights_sha256":derived["weights_sha256"],"input_sha256":derived["input_sha256"],
            "rows":len(derived["predictions"]),"result":"exact_match","attribution":OWNER}

def compare(ib,left,right,budget):
    a=run(ib,left,budget);b=run(ib,right,budget)
    return {"schema":"steadyrun.compare.v1","input_sha256":sha(ib),
            "weights_left_sha256":sha(left),"weights_right_sha256":sha(right),
            "count":len(a["predictions"]),
            "different":[{"id":x["id"],"left_class":x["class"],"right_class":y["class"]}
                         for x,y in zip(a["predictions"],b["predictions"]) if x["class"]!=y["class"]],
            "attribution":OWNER}

def source(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        m=z.getinfo("automobile/imports-85.data")
        if m.file_size>200_000: raise ValueError("archive data too large")
        f=csv.reader(io.StringIO(z.read(m).decode("ascii")),strict=True);out=[];total=0
        for i,r in enumerate(f):
            if not r: continue
            total+=1
            if len(r)!=26:raise ValueError("wrong upstream row shape")
            if not all(r[j]!="?" for j in FIELDS.values()) or r[6]=="?":continue
            x={k:float(r[j]) for k,j in FIELDS.items()}
            if not all(isnum(v) for v in x.values()) or not ENTRY.fullmatch(r[6]): raise ValueError("invalid source record")
            out.append((f"row-{i+1}",r[2],r[6],x))
        if len(out)<180: raise ValueError("incomplete source")
    return out,total

def fit_mat(rows,classes,features,style,penalty=1):
    means=[statistics.fmean(r[3][k] for r in rows) for k in features]
    sd=[statistics.pstdev(r[3][k] for r in rows) or 1.0 for k in features]
    x=[[1.0,*[(r[3][k]-a)/v for k,a,v in zip(features,means,sd)]] for r in rows];n=len(x[0])
    if style=="centroid":
        beta=[]
        for c in classes:
            cv=[u[1:] for u,r in zip(x,rows) if r[2]==c];center=[statistics.fmean(u[j] for u in cv) for j in range(n-1)]
            beta.append([-sum(s*s for s in center),*[2*s for s in center]])
    else:
        a=[[math.fsum(v[i]*v[j] for v in x)+(penalty if i==j and i else 0)
            for j in range(n)] for i in range(n)]
        for i in range(n):
            a[i]+=[math.fsum(v[i] for v,r in zip(x,rows) if r[2]==c) for c in classes]
        for i in range(n):
            j=max(range(i,n),key=lambda k:abs(a[k][i]))
            a[i],a[j]=a[j],a[i];f=a[i][i];a[i]=[q/f for q in a[i]]
            for k in range(n):
                if i!=k:
                    f=a[k][i];a[k]=[u-f*v for u,v in zip(a[k],a[i])]
        beta=[[a[i][n+k] for i in range(n)] for k in range(len(classes))]
    actual=[[q/s for q,s in zip(b[1:],sd)] for b in beta]
    bias=[round(b[0]-math.fsum(q*v for q,v in zip(w,means)),12) for b,w in zip(beta,actual)]
    return valid({"schema":SCHEMA,"attribution":OWNER,"fields":list(features),"classes":classes,
                  "matrix":[[round(q,12) for q in w] for w in actual],"bias":bias})

def assess(rows,predict,classes):
    counts=Counter(r[2] for r in rows);hit=Counter()
    for _,_,c,x in rows:
        if predict(x)==c: hit[c]+=1
    return {"rows":len(rows),"hits":sum(hit.values()),"by_class":{c:[hit[c],counts[c]] for c in classes},
            "macro_recall":round(statistics.fmean(hit[c]/counts[c] for c in classes if counts[c]),9)}

def train(b,out):
    rows,all_rows=source(b)
    # Hold out complete manufacturers. A label set is supported only if represented in fit.
    # The cohort boundaries are fixed strings independently of model scoring.
    dev_makes={"audi","buick","dodge","honda","mercury","plymouth","saab"}
    test_makes={"bmw","isuzu","jaguar","mitsubishi","peugot","volkswagen","volvo"}
    fit=[r for r in rows if r[1] not in dev_makes|test_makes]
    dev0=[r for r in rows if r[1] in dev_makes];test0=[r for r in rows if r[1] in test_makes]
    classes=sorted(set(r[2] for r in fit))
    dev=[r for r in dev0 if r[2] in classes];test=[r for r in test0 if r[2] in classes]
    if min(len(fit),len(dev),len(test))<30: raise ValueError("cohorts too small")
    fitted={"centroid":fit_mat(fit,classes,list(FIELDS),"centroid"),
            **{f"ridge-{a}":fit_mat(fit,classes,list(FIELDS),"ridge",a) for a in (1,5,20)}}
    simple=fit_mat(fit,classes,SIMPLE,"centroid")
    majority=Counter(r[2] for r in fit).most_common(1)[0][0]
    def pred(m):return lambda x:classify(m,x)[0][0]
    de={k:assess(dev,pred(m),classes) for k,m in fitted.items()}
    k=max(de,key=lambda v:(de[v]["macro_recall"],de[v]["hits"],v))
    m=fitted[k];wb=dmp(m).encode()
    test_eval={z:assess(test,pred(w),classes) for z,w in fitted.items()}
    test_eval.update({"length_only":assess(test,pred(simple),classes),"majority":assess(test,lambda x:majority,classes)})
    example=[{"id":i,"features":x} for i,a,c,x in test[:6]];ib=dmp(example).encode();rb=dmp(run(ib,wb,1000)).encode()
    ev={"attribution":OWNER,"source_sha256":sha(b),"original_rows":all_rows,"fit_rows":len(fit),
        "development_makes":sorted(dev_makes & set(r[1] for r in dev)),"test_makes":sorted(test_makes & set(r[1] for r in test)),
        "holdout_sha256":sha(dmp(test).encode()),"selected":k,"development":de,"test":test_eval,
        "test_available":len(test0),"excluded_missing":all_rows-len(rows),
        "fit_makes":sorted(set(r[1] for r in fit))}
    alternate=dmp(fitted["ridge-1"]).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,data in (("weights.json",wb),("evaluation.json",dmp(ev).encode()),("example.json",ib),
                   ("example-result.json",rb),("example-check.json",dmp(check(ib,wb,rb)).encode()),
                   ("ridge-comparator.json",alternate),("example-comparison.json",dmp(compare(ib,wb,alternate,1000)).encode())):
        (out/f).write_bytes(data)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("run","check","compare"):
        q=s.add_parser(k);q.add_argument("input",type=Path)
        q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k in ("run","compare"):q.add_argument("--max-terms",type=int,default=1000000)
        if k=="check":q.add_argument("receipt",type=Path)
        if k=="compare":q.add_argument("other_weights",type=Path)
    q=s.add_parser("train");q.add_argument("archive",type=Path);q.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(read(a.archive,2_000_000),a.output);return 0
        b=read(a.input,12_000_000);w=read(a.weights,2_000_000)
        if a.cmd=="run":out=run(b,w,a.max_terms)
        elif a.cmd=="compare":out=compare(b,w,read(a.other_weights,2_000_000),a.max_terms)
        else:out=check(b,w,read(a.receipt,15_000_000))
        print(dmp(out),end="");return 0
    except (ValueError,TypeError,KeyError,OverflowError,OSError,csv.Error,zipfile.BadZipFile) as e:
        print(f"steadyrun: {e}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
