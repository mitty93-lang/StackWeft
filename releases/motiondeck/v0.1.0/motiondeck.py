"""Offline waist-free wrist-motion exercise inventory and quality check."""
import argparse,collections,csv,hashlib,io,json,math,re,statistics,zipfile
from pathlib import Path
ZIP="16ad0ce709f3f00df18f348610d15bce0884b79e2143f57f446493673f02b8e0"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
W=100
LE={"4":"walking","5":"stairs","9":"cycling","10":"jogging","11":"running"}
LABELS=sorted(LE.values())
RAW=["ax","ay","az","gx","gy","gz"]
NAMES=["accel_magnitude_mean","accel_magnitude_sd","gyro_magnitude_mean","gyro_magnitude_sd","accel_abs_change","gyro_abs_change"]+[f"sd_{x}" for x in RAW]+[f"accel_band_{k}" for k in (1,2,3,4,6,8)]
BANDS=[[(math.cos(math.tau*k*i/W),math.sin(math.tau*k*i/W)) for i in range(W)] for k in (1,2,3,4,6,8)]
def canon(v):
    if isinstance(v,dict):return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def summarize(w):
    if len(w)!=W:raise ValueError("expected 100 samples")
    cols=list(zip(*w))
    a=[math.sqrt(x*x+y*y+z*z) for x,y,z,_,_,_ in w]
    g=[math.sqrt(x*x+y*y+z*z) for _,_,_,x,y,z in w]
    a0=statistics.mean(a);g0=statistics.mean(g)
    delta=lambda s:math.fsum(abs(p-q) for p,q in zip(s[1:],s[:-1]))/(W-1)
    sd=[statistics.pstdev(v) for v in cols]
    bands=[math.hypot(math.fsum((v-a0)*c for v,(c,_) in zip(a,p)),math.fsum((v-a0)*s for v,(_,s) in zip(a,p)))/W for p in BANDS]
    return tuple(round(q,8) for q in [a0,statistics.pstdev(a),g0,statistics.pstdev(g),delta(a),delta(g)]+sd+bands)
def wrist(values):
    q=tuple(float(v) for v in values)
    if len(q)!=6 or any(not math.isfinite(v) or abs(v)>5000 for v in q):raise ValueError("nonfinite or unsupported wrist observation")
    return q
def load_source(b):
    if sha(b)!=ZIP:raise ValueError("wrong MHEALTH archive revision")
    p={};qa=collections.Counter()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for n in z.namelist():
            m=re.fullmatch(r"MHEALTHDATASET/mHealth_subject([0-9]+)\.log",n)
            if not m:continue
            subject=int(m[1]);current=None;win=[];out=[]
            with z.open(n) as f:
                for r in f:
                    v=r.split()
                    if not v:continue
                    if len(v)!=24:qa["malformed_rows"]+=1;current=None;win=[];continue
                    k=LE.get(v[-1].decode("ascii"))
                    if k!=current:current=k;win=[]
                    if k is None:continue
                    try: u=wrist(v[14:20])
                    except ValueError:qa["invalid_wrist_rows"]+=1;win=[];continue
                    win.append(u)
                    if len(win)==W:
                        out.append((k,summarize(win)));win=[]
            p[subject]=out
    if set(p)!=set(range(1,11)):raise ValueError("unexpected set of official subject files")
    return p,dict(qa)
def desktop_extract(t):
    z=csv.reader(io.StringIO(t),strict=True)
    if next(z,[])!=RAW:raise ValueError("expected only ax,ay,az,gx,gy,gz without other sensors")
    win=[];out=[]
    for v in z:
        if not any(v):continue
        win.append(wrist(v))
        if len(win)==W:out.append(summarize(win));win=[]
    return out,len(win)
def fit(data,mode,mix):
    idx={"accel":[0,1,4],"summary":list(range(12)),"spectral":list(range(18))}[mode]
    col=list(zip(*(x for _,x in data)));center=[statistics.mean(col[i]) for i in idx];scale=[statistics.pstdev(col[i]) or 1. for i in idx]
    d={}
    for label in LABELS:
        group=[[(x[i]-m)/s for i,m,s in zip(idx,center,scale)] for y,x in data if label==y]
        means=list(zip(*group));var=[max(.03,(1-mix)+mix*statistics.pvariance(v)) for v in means]
        d[label]={"mean":[statistics.mean(q) for q in means],"prec":[1/v for v in var],"offset":math.fsum(math.log(v) for v in var)}
    return {"kind":mode,"mix":mix,"indices":idx,"center":center,"scale":scale,"classes":d}
def ranks(m,x):
    z=[(x[i]-a)/s for i,a,s in zip(m["indices"],m["center"],m["scale"])]
    def q(v):
        return (math.fsum((a-b)**2*p for a,b,p in zip(z,v["mean"],v["prec"]))+v["offset"])/len(z)
    return sorted((q(v),k) for k,v in m["classes"].items())
def score(rows,f):
    m={y:{k:0 for k in LABELS} for y in LABELS}
    for y,x in rows:m[y][f(x)]+=1
    def f1(y):
        d=sum(m[y].values())+sum(k[y] for k in m.values())
        return 2*m[y][y]/d if d else 0
    return {"rows":len(rows),"correct":sum(m[y][y] for y in LABELS),"macro_f1":round(statistics.mean(map(f1,LABELS)),8),"matrix":m}
def train(p,qa):
    trn=list(range(1,7));dv=[7,8];tst=[9,10]
    a=[q for k in trn for q in p[k]];v0=[q for k in dv for q in p[k]];t0=[q for k in tst for q in p[k]]
    keys={x for _,x in a};v=[(y,x) for y,x in v0 if x not in keys];keys.update(x for _,x in v)
    t=[(y,x) for y,x in t0 if x not in keys]
    if not all({y for y,_ in z}==set(LABELS) for z in (a,v,t)):raise ValueError("evaluation partition misses activity label")
    rs=[]
    for kind in ("accel","summary","spectral"):
        for mix in (0.,.35,.7):
            m=fit(a,kind,mix);q=score(v,lambda x:ranks(m,x)[0][1]);rs.append({"kind":kind,"mix":mix,"correct":q["correct"],"macro_f1":q["macro_f1"]})
    best=max(rs,key=lambda q:(q["macro_f1"],q["correct"],-q["mix"]))
    model=fit(a+v,best["kind"],best["mix"]);base=fit(a+v,"accel",0.)
    ref=sorted(collections.Counter(y for y,_ in a+v).items(),key=lambda q:(-q[1],q[0]))[0][0]
    def mark(g,rows):return {"participants":len(g),"windows":len(rows),"group_sha256":sha(j(g).encode())}
    e={"source_exclusions":qa,"raw_subjects":len(p),"samples_per_window":W,"validation_exact_overlap_removed":len(v0)-len(v),"holdout_exact_overlap_removed":len(t0)-len(t),
       "splits":{"train":mark(trn,a),"development":mark(dv,v),"test":mark(tst,t)},"fit_final_windows":len(a+v),"validation":rs,"selected":best,
       "holdout_sha256":sha(("".join(j([y,x]) for y,x in t)).encode()),"holdout":{"model":score(t,lambda x:ranks(model,x)[0][1]),
       "accel_centroid":score(t,lambda x:ranks(base,x)[0][1]),"majority":score(t,lambda _:ref)}}
    return {"schema":"motiondeck.v1","attribution":CREDIT,"source_zip_sha256":ZIP,"features":NAMES,"model":model},e,t
def validate(w):
    if w.get("schema")!="motiondeck.v1" or w.get("attribution")!=CREDIT or w.get("source_zip_sha256")!=ZIP or w.get("features")!=NAMES:raise ValueError("invalid dataset or model contract")
    m=w["model"];ix=m["indices"];n=len(ix);f=lambda v:type(v) in (float,int) and math.isfinite(v)
    if not n or set(m["classes"])!=set(LABELS) or len(set(ix))!=n or any(type(i) is not int or not 0<=i<len(NAMES) for i in ix):raise ValueError("invalid model dimensions")
    if any(len(m[k])!=n or not all(map(f,m[k])) for k in ("center","scale")) or any(s<=0 for s in m["scale"]):raise ValueError("invalid scaling")
    for q in m["classes"].values():
        if any(len(q[k])!=n or not all(map(f,q[k])) for k in ("mean","prec")) or any(s<=0 for s in q["prec"]) or not f(q["offset"]):raise ValueError("invalid trained activity class")
    return w
def read_summary(t):
    rr=csv.reader(io.StringIO(t),strict=True);h=next(rr,[])
    if h not in (["window"]+NAMES,["window"]+NAMES+["reference"]):raise ValueError("unexpected wrist summary header")
    out=[];seen=set();n=len(NAMES)
    for r in rr:
        if not any(r):continue
        if len(r)!=len(h) or not r[0].strip() or r[0] in seen:raise ValueError("invalid or repeated window ID")
        seen.add(r[0]);x=tuple(float(q) for q in r[1:n+1]);y=r[-1] if len(h)==n+2 else None
        if any(not math.isfinite(v) or v<0 or v>20000 for v in x) or (y is not None and y not in LABELS):raise ValueError("invalid summary value or optional reference")
        out.append((r[0],x,y))
    if not out:raise ValueError("no measured windows")
    return out
def review(rows,w):
    out=[]
    for k,x,y in rows:
        r=ranks(w["model"],x);gap=r[1][0]-r[0][0]
        out.append({"window":k,"pattern":r[0][1],"runner_up":r[1][1],"reference":y,"distance_gap":round(gap,7),"review":gap<.3})
    return {"windows":out,"review_count":sum(r["review"] for r in out),"window_count":len(out)}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("summarize");q.add_argument("input",type=Path)
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":r=review(read_summary(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))))
        elif a.cmd=="summarize":
            import sys
            s,left=desktop_extract(a.input.read_text(encoding="utf-8"));writer=csv.writer(sys.stdout,lineterminator="\n");writer.writerow(["window"]+NAMES)
            for i,v in enumerate(s,1):writer.writerow([f"window-{i}",*v])
            if left:print(f"Ignored {left} trailing samples outside complete windows.",file=sys.stderr)
            return 0
        else:
            w,r,_=train(*load_source(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,TypeError,KeyError,OverflowError,OSError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
