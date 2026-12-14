"""PairVerdict: a hash-bound paired model audit and a genuine numerical handwriting example."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import statistics
import sys
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
HEX=re.compile(r"[0-9a-f]{64}")
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
D=tuple(range(10))

def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p,n):
    if p.stat().st_size>n:raise ValueError("file exceeds byte limit")
    return p.read_bytes()
def parse(b):
    def uniq(items):
        o={}
        for k,v in items:
            if k in o:raise ValueError("duplicate JSON key")
            o[k]=v
        return o
    return json.loads(b,object_pairs_hook=uniq)
def label(x):
    if type(x)!=int or x not in D:raise ValueError("label must be an integer from 0 through 9")
    return x
def pixel(x):
    if not isinstance(x,str) or not HEX.fullmatch(x):raise ValueError("ink_hex needs exactly 64 lower-case hex digits")
    return int(x,16)
def norm(n):
    coords=[(i//16,i%16) for i in range(256) if n>>(255-i)&1]
    if not coords:return 0
    rr,cc=zip(*coords);r0,r1=min(rr),max(rr);c0,c1=min(cc),max(cc)
    # Center each actual drawing and map its occupied box onto the inner 14 by 14 grid.
    h=r1-r0+1;w=c1-c0+1;aspect=max(h,w)
    y0=(16-max(1,round(h*14/aspect)))//2
    x0=(16-max(1,round(w*14/aspect)))//2
    original=set(coords);out=0
    for r in range(16):
        for c in range(16):
            i=r-y0;j=c-x0
            if 0<=i<max(1,round(h*14/aspect)) and 0<=j<max(1,round(w*14/aspect)):
                p=(min(r1,r0+int((i+.5)*aspect/14)),min(c1,c0+int((j+.5)*aspect/14)))
                if p in original:out|=1<<(255-r*16-c)
    return out

def source(b):
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        ms=[i for i in z.infolist() if i.filename.split("/")[-1]=="semeion.data"]
        if len(ms)!=1 or ms[0].file_size>5_000_000:raise ValueError("unexpected published archive members")
        data=z.read(ms[0]).decode("ascii")
    by={};n=0
    for line in data.splitlines():
        p=line.split()
        if not p:continue
        n+=1
        if len(p)!=266 or any(x not in ("0.0000","1.0000","0","1","0.0","1.0") for x in p):
            raise ValueError("unexpected original pixel or label convention")
        y=[i for i,x in enumerate(p[256:]) if x in ("1","1.0000","1.0")]
        if len(y)!=1:raise ValueError("source row needs one recorded digit label")
        z=int("".join("1" if x in ("1","1.0","1.0000") else "0" for x in p[:256]),2);h=f"{z:064x}"
        by.setdefault(h,[]).append(y[0])
    if n<1500:raise ValueError("source unexpectedly small")
    excluded=sum(len(v) for v in by.values() if len(v)!=1)
    return [(h,v[0]) for h,v in sorted(by.items()) if len(v)==1],n,excluded

def split(rows):
    a=[];b=[];c=[]
    for k in D:
        r=sorted((x for x in rows if x[1]==k),key=lambda x:sha(("pairverdict:v1:"+x[0]).encode()))
        if len(r)<30:raise ValueError("insufficient examples for one digit")
        n=len(r);i=n*3//5;j=n*4//5
        a+=r[:i];b+=r[i:j];c+=r[j:]
    return a,b,c
def nn(v,refs,k):
    near=sorted(((v^x).bit_count(),y,i) for i,(x,y) in enumerate(refs))[:k]
    c=Counter(y for d,y,i in near);distance={y:sum(d for d,j,i in near if j==y) for y in c}
    return min(c,key=lambda y:(-c[y],distance[y],y))
def make_refs(rows,mode):
    return [(norm(pixel(h)) if mode=="centered" else pixel(h),y) for h,y in rows]
def select(rows,refs,k,mode):
    c=Counter();n=Counter()
    for h,y in rows:
        v=pixel(h);p=nn(norm(v) if mode=="centered" else v,refs,k)
        c[y]+=p==y;n[y]+=1
    return {"correct":sum(c.values()),"count":len(rows),"macro_recall":round(statistics.fmean(c[y]/n[y] for y in D if n[y]),10)}

def valid(w):
    if not isinstance(w,dict) or set(w)!={"schema","attribution","fit_refs","mode","neighbors","majority","dataset_sha256"} or w["schema"]!="pairverdict.recognizer.v1":
        raise ValueError("invalid recognizer release")
    ref=w["fit_refs"]
    if not isinstance(ref,list) or not 100<=len(ref)<=2000 or any(not isinstance(r,list) or len(r)!=2 for r in ref):
        raise ValueError("malformed prototypes")
    for h,y in ref:pixel(h);label(y)
    if len({x[0] for x in ref})!=len(ref):raise ValueError("duplicate fitting bitmap")
    if w["mode"] not in ("raw","centered") or w["neighbors"] not in (1,3,5):raise ValueError("unknown fitted mode")
    label(w["majority"])
    return w

def refs_for(w):
    return make_refs(w["fit_refs"],w["mode"]),make_refs(w["fit_refs"],"raw")
def prediction(ib,wb):
    w=valid(parse(wb));a,b=refs_for(w);x=parse(ib)
    if not isinstance(x,list) or not 1<=len(x)<=2000:raise ValueError("expected up to two thousand bitmap rows")
    seen=set();out=[]
    for r in x:
        if not isinstance(r,dict) or set(r)!={"id","ink_hex"} or not isinstance(r["id"],str) or not KEY.fullmatch(r["id"]) or r["id"] in seen:
            raise ValueError("invalid bitmap row or duplicate ID")
        v=pixel(r["ink_hex"]);seen.add(r["id"])
        out.append({"id":r["id"],"candidate":nn(norm(v) if w["mode"]=="centered" else v,a,w["neighbors"]),
                    "raw":nn(v,b,3),"majority":w["majority"]})
    return {"schema":"pairverdict.predictions.v1","attribution":OWNER,"input_sha256":sha(ib),"weights_sha256":sha(wb),"records":out}

def audit(truthb,predb,policyb):
    truth=parse(truthb);p=parse(predb);rules=parse(policyb)
    if not isinstance(truth,list) or not 1<=len(truth)<=2000 or not isinstance(p,dict) or set(p)!={"schema","attribution","input_sha256","weights_sha256","records"} or p["schema"]!="pairverdict.predictions.v1":
        raise ValueError("invalid truth or prediction container")
    if any(not isinstance(p[k],str) or not HEX.fullmatch(p[k]) for k in ("input_sha256","weights_sha256")):
        raise ValueError("missing model or prediction input fingerprint")
    if not isinstance(rules,dict) or set(rules)!={"min_support","max_recall_drop"} or type(rules["min_support"])!=int or not 1<=rules["min_support"]<=2000 or type(rules["max_recall_drop"]) not in (int,float) or not 0<=rules["max_recall_drop"]<=1:
        raise ValueError("invalid reviewer thresholds")
    y={};r={}
    for z in truth:
        if not isinstance(z,dict) or set(z)!={"id","label"} or not isinstance(z["id"],str) or not KEY.fullmatch(z["id"]) or z["id"] in y:
            raise ValueError("bad truth ID or label record")
        y[z["id"]]=label(z["label"])
    if not isinstance(p["records"],list) or len(p["records"])!=len(y):raise ValueError("candidate/baseline cohort size differs")
    for z in p["records"]:
        if not isinstance(z,dict) or set(z)!={"id","candidate","raw","majority"} or not isinstance(z["id"],str) or not KEY.fullmatch(z["id"]) or z["id"] in r:
            raise ValueError("bad prediction ID or model record")
        r[z["id"]]=tuple(label(z[k]) for k in ("candidate","raw","majority"))
    if set(y)!=set(r):raise ValueError("missing/unmatched record ID")
    per=[];paired=Counter();all_hits=Counter();found=0
    for digit in D:
        ids=sorted(k for k in y if y[k]==digit);n=len(ids)
        if not n:continue
        ac,bc,mc=(sum(r[i][j]==digit for i in ids) for j in range(3))
        solo=sum(r[i][0]==digit and r[i][1]!=digit for i in ids)
        ref=sum(r[i][1]==digit and r[i][0]!=digit for i in ids)
        paired.update({"candidate_only":solo,"raw_only":ref,"both_correct":ac-solo,"neither_correct":n-ac-ref})
        all_hits.update({"candidate":ac,"raw":bc,"majority":mc})
        statuses=[]
        if n<rules["min_support"]:statuses.append("low_support")
        if (bc-ac)/n>rules["max_recall_drop"]:statuses.append("candidate_recall_drop")
        found+=bool(statuses)
        per.append({"digit":digit,"count":n,"candidate_correct":ac,"raw_correct":bc,"majority_correct":mc,
                    "candidate_minus_raw_recall":round((ac-bc)/n,8),"conditions":statuses})
    missing=sorted(set(D)-set(y.values()))
    return {"schema":"pairverdict.audit.v1","attribution":OWNER,"truth_sha256":sha(truthb),"predictions_sha256":sha(predb),
            "policy_sha256":sha(policyb),"count":len(y),"correct":dict(all_hits),"paired":dict(paired),"classes":per,
            "missing_classes":missing,"disposition":"needs_review" if found or missing else "no_configured_condition_triggered"}

def verify(tr,p,pol,receipt):
    r=audit(tr,p,pol)
    if r!=parse(receipt):raise ValueError("paired evidence differs from exact audit replay")
    return {"schema":"pairverdict.verify.v1","attribution":OWNER,"audit_sha256":sha(receipt),"count":r["count"],"result":"exact_semantic_replay"}

def train(blob,out):
    r,n,removed=source(blob);fit,dev,test=split(r);pool=[]
    for mode in ("centered","raw"):
        refs=make_refs(fit,mode)
        for k in (1,3,5):
            a=select(dev,refs,k,mode);pool.append((a["macro_recall"],a["correct"],mode,k,a))
    best=max(pool,key=lambda q:q[:4]);_,_,mode,k,_=best
    w=valid({"schema":"pairverdict.recognizer.v1","attribution":OWNER,"fit_refs":[list(r) for r in fit],"mode":mode,"neighbors":k,
             "majority":Counter(y for h,y in fit).most_common(1)[0][0],"dataset_sha256":sha(blob)})
    wb=dump(w).encode()
    examples=[{"id":f"heldout-{i+1:04d}","ink_hex":h} for i,(h,y) in enumerate(test)]
    truth=[{"id":row["id"],"label":y} for row,(h,y) in zip(examples,test)]
    ib=dump(examples).encode();tb=dump(truth).encode();pred=prediction(ib,wb);pb=dump(pred).encode()
    pol=dump({"min_support":25,"max_recall_drop":0.05}).encode();ab=dump(audit(tb,pb,pol)).encode()
    ev={"attribution":OWNER,"source_sha256":sha(blob),"source_rows":n,"duplicate_vectors_excluded":removed,"fit_count":len(fit),"development_count":len(dev),
        "holdout_sha256":sha(dump(test).encode()),"chosen_mode":mode,"chosen_neighbors":k,
        "development":[{"mode":mode,"neighbors":k,**a} for _,_,mode,k,a in pool], "test":parse(ab)}
    out.mkdir(parents=True,exist_ok=True)
    for name,b in (("weights.json",wb),("evaluation.json",dump(ev).encode()),("example.json",ib),("example-truth.json",tb),
               ("example-predictions.json",pb),("example-policy.json",pol),("example-audit.json",ab),
               ("example-verify.json",dump(verify(tb,pb,pol,ab)).encode())):
        (out/name).write_bytes(b)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("train");a.add_argument("archive",type=Path);a.add_argument("output",type=Path)
    a=s.add_parser("predict");a.add_argument("input",type=Path);a.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
    for k in ("audit","verify"):
        a=s.add_parser(k);a.add_argument("truth",type=Path);a.add_argument("predictions",type=Path);a.add_argument("policy",type=Path)
        if k=="verify":a.add_argument("receipt",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train":train(read(a.archive,5_500_000),a.output);return 0
        if a.cmd=="predict":r=prediction(read(a.input,700000),read(a.weights,800000))
        else:
            d=[read(a.truth,600000),read(a.predictions,900000),read(a.policy,10000)]
            r=audit(*d) if a.cmd=="audit" else verify(*d,read(a.receipt,200000))
        print(dump(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError,zipfile.BadZipFile) as e:
        print(f"pairverdict: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())
