"""Offline review of recorded gesture feature windows for input research."""
import argparse,collections,csv,hashlib,io,json,math,re,statistics,zipfile
from pathlib import Path
ZIP="e82247b6478e5a1c5ad621c1f2cc1bb878547c51f01f4e6226abb2a4819ce4ee"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
LABELS=["rest","fist","flexion","extension","radial","ulnar"]
NAMES=[f"{p}{n}" for p in ("log_rms_","share_","log_change_") for n in range(1,9)]
CAP=128
def canon(v):
    if isinstance(v,dict):return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def summarize(w):
    cols=list(zip(*w))
    amp=[math.sqrt(math.fsum(a*a for a in c)/len(c)) for c in cols]
    change=[math.fsum(abs(a-b) for a,b in zip(c,c[1:]))/(len(c)-1) for c in cols]
    total=math.fsum(amp) or 1.
    return tuple(round(q,10) for q in [*(math.log1p(a*1e5) for a in amp),*(a/total for a in amp),*(math.log1p(v*1e5) for v in change)])
def raw_windows(stream,source_mode=False,qa=None):
    h=stream.readline().decode("ascii").strip().split("\t")
    raw=["time"]+[f"channel{k}" for k in range(1,9)]
    if h!=(raw+["class"] if source_mode else raw):raise ValueError("unexpected raw recording columns")
    observations=[]; label=None;prev=None
    for r,line in enumerate(stream,2):
        s=line.strip().split(b"\t")
        if not any(s):continue
        try:
            if len(s)!=(10 if source_mode else 9):raise ValueError(f"wrong recorded channel count on line {r}")
            t=int(s[0]);vals=tuple(float(k) for k in s[1:9]); z=int(s[9]) if source_mode else 1
            if not all(math.isfinite(v) and abs(v)<=1. for v in vals):raise ValueError(f"invalid signal on line {r}")
        except ValueError:
            if not source_mode:raise
            if qa is not None:qa["rejected_malformed_rows"]+=1
            observations=[];label=None;prev=None;continue
        if z!=label or (prev is not None and (t<prev or t-prev>100)):
            observations=[];label=z
        prev=t
        if not 1<=z<=6:continue
        observations.append(vals)
        if len(observations)==CAP:
            yield (LABELS[z-1] if source_mode else None,summarize(observations));observations=[]
def archive(b):
    if sha(b)!=ZIP:raise ValueError("wrong pinned authentic EMG archive")
    people=collections.defaultdict(list);members=0;qa=collections.Counter()
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for name in sorted(z.namelist()):
            k=re.fullmatch(r"EMG_data_for_gestures-master/([0-9]{2})/[12]_raw_data_[^/]+\.txt",name)
            if k:
                with z.open(name) as f:people[k[1]].extend(raw_windows(f,True,qa))
                members+=1
    if len(people)!=36 or members!=72:raise ValueError("unexpected recorded study partition")
    return dict(people),dict(qa)
def fit(a,feature_set,mix):
    indices={"amplitude":list(range(8)),"relative":list(range(8,16)),"full":list(range(24))}[feature_set]
    X=[x for _,x in a];cols=list(zip(*X))
    mean=[statistics.mean(cols[i]) for i in indices];scale=[statistics.pstdev(cols[i]) or 1. for i in indices]
    cls={}
    for k in LABELS:
        x=[tuple((u[i]-m)/s for i,m,s in zip(indices,mean,scale)) for y,u in a if y==k]
        q=list(zip(*x));v=[max(.04,(1-mix)+mix*statistics.pvariance(a)) for a in q]
        cls[k]={"mean":[statistics.mean(l) for l in q],"invvar":[1/vv for vv in v],"offset":math.fsum(math.log(vv) for vv in v)}
    return {"feature_set":feature_set,"indices":indices,"center":mean,"scale":scale,"class":cls,"mix":mix}
def rank(m,x):
    q=[(x[i]-a)/s for i,a,s in zip(m["indices"],m["center"],m["scale"])]
    def dist(r):
        return (r["offset"]+math.fsum((a-b)**2*v for a,b,v in zip(q,r["mean"],r["invvar"])))/len(q)
    return sorted((dist(v),k) for k,v in m["class"].items())
def score(rows,f):
    mat={k:{j:0 for j in LABELS} for k in LABELS}
    for y,x in rows:mat[y][f(x)]+=1
    def f1(k):
        d=sum(mat[k].values())+sum(p[k] for p in mat.values())
        return 2*mat[k][k]/d if d else 0.
    return {"windows":len(rows),"correct":sum(v[k] for k,v in mat.items()),"macro_f1":round(statistics.mean(f1(k) for k in LABELS),8),"confusion":mat}
def train(people,source_qa):
    g=sorted(people,key=lambda k:sha(("GestureBench.subjects:"+k).encode()))
    a=[v for k in g[:24] for v in people[k]];v0=[v for k in g[24:30] for v in people[k]];t0=[v for k in g[30:] for v in people[k]]
    vec={x for _,x in a};v=[r for r in v0 if r[1] not in vec];vec.update(x for _,x in v)
    t=[r for r in t0 if r[1] not in vec]
    if not all({y for y,_ in q}==set(LABELS) for q in (a,v,t)):raise ValueError("a holdout partition has missing target classes")
    trials=[]
    for name in ("amplitude","relative","full"):
        for mix in (0.,.35,.7):
            m=fit(a,name,mix);q=score(v,lambda x:rank(m,x)[0][1])
            trials.append({"features":name,"mix":mix,"macro_f1":q["macro_f1"],"correct":q["correct"]})
    best=max(trials,key=lambda r:(r["macro_f1"],r["correct"],-r["mix"]))
    m=fit(a+v,best["features"],best["mix"]);base=fit(a+v,"amplitude",0.)
    majority=sorted(collections.Counter(y for y,_ in a+v).items(),key=lambda z:(-z[1],z[0]))[0][0]
    def idset(k):return sha((",".join(sorted(k))+"\n").encode())
    def split(k,r):return {"people":len(k),"windows":len(r),"group_sha256":idset(k)}
    e={"recorded_people":len(g),"source_quality":source_qa,"window_samples":CAP,"rows_development_feature_overlap_removed":len(v0)-len(v),"rows_holdout_feature_overlap_removed":len(t0)-len(t),
       "fit_final_windows":len(a+v),"splits":{"train":split(g[:24],a),"development":split(g[24:30],v),"holdout":split(g[30:],t)},
       "holdout_rows_sha256":sha(("".join(j([y,x]) for y,x in t)).encode()),"development_candidates":trials,"selected":best,
       "holdout":{"model":score(t,lambda x:rank(m,x)[0][1]),"amplitude_centroid":score(t,lambda x:rank(base,x)[0][1]),"majority":score(t,lambda _:majority)}}
    return {"schema":"gesturebench.v1","attribution":CREDIT,"data_zip_sha256":ZIP,"features":NAMES,"model":m},e,t
def validate(w):
    if w.get("schema")!="gesturebench.v1" or w.get("attribution")!=CREDIT or w.get("data_zip_sha256")!=ZIP or w.get("features")!=NAMES:raise ValueError("invalid exported model identifiers")
    m=w["model"];ix=m["indices"];n=len(ix)
    good=lambda x:type(x) in (int,float) and math.isfinite(x)
    if not n or len(set(ix))!=n or any(type(i) is not int or not 0<=i<24 for i in ix) or set(m["class"])!=set(LABELS):raise ValueError("invalid feature indices")
    if any(len(m[k])!=n or not all(map(good,m[k])) for k in ("center","scale")) or any(v<=0 for v in m["scale"]):raise ValueError("invalid fitted scaling")
    for q in m["class"].values():
        if any(len(q[k])!=n or not all(map(good,q[k])) for k in ("mean","invvar")) or any(v<=0 for v in q["invvar"]) or not good(q["offset"]):raise ValueError("invalid class means/variances")
    return w
def read_summary(s):
    r=csv.reader(io.StringIO(s),strict=True);h=next(r,[])
    if h not in (["window"]+NAMES,["window"]+NAMES+["reference"]):raise ValueError("expected window plus 24 aggregate features")
    out=[];seen=set()
    for i,row in enumerate(r,2):
        if not any(row):continue
        if len(row)!=len(h) or not row[0].strip() or row[0] in seen:raise ValueError(f"bad or duplicate window at line {i}")
        seen.add(row[0]);x=tuple(float(v) for v in row[1:25]); y=row[25] if len(h)==26 else None
        if not all(math.isfinite(q) and 0<=q<=20 for q in x) or any(v>1 for v in x[8:16]):raise ValueError(f"feature out of format at line {i}")
        if y is not None and y not in LABELS:raise ValueError(f"unknown reference at line {i}")
        out.append((row[0],x,y))
    if not out:raise ValueError("no summary windows")
    return out
def audit(rows,w):
    out=[]
    for name,x,y in rows:
        r=rank(w["model"],x)
        q=(r[1][0]-r[0][0])
        out.append({"window":name,"observational_pattern":r[0][1],"runner_up":r[1][1],"reference":y,"score_gap":round(q,8),"needs_review":q<.2})
    return {"window_count":len(out),"review_count":sum(q["needs_review"] for q in out),"windows":out}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("summarize");q.add_argument("input",type=Path)
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":r=audit(read_summary(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))))
        elif a.cmd=="summarize":
            import sys
            with a.input.open("rb") as source:
                out=csv.writer(sys.stdout,lineterminator="\n");out.writerow(["window"]+NAMES)
                for k,(_,x) in enumerate(raw_windows(source),1):out.writerow([str(k),*x])
            return 0
        else:
            w,r,_=train(*archive(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,TypeError,KeyError,OverflowError,OSError,zipfile.BadZipFile,csv.Error) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
