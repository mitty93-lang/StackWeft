"""Offline reading of recorded isolated lowercase stylus strokes."""
import argparse,bisect,collections,hashlib,io,json,math,re,zipfile
from pathlib import Path
SOURCE="0881b522911b99d9922820289441b50fd3d307f71cd7f9cc70e86872424a5f90"
DATA="cc56f72f8477e763dd06a44746ba05a679e9232468aac93b3a7aad46a0300d61"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ALPHABET="abcdefghijklmnopqrstuvwxyz"
D=96
def j(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def points(strokes):
    if not isinstance(strokes,list) or not 1<=len(strokes)<=10:raise ValueError("expected one to ten strokes")
    total=0
    for s in strokes:
        if not isinstance(s,list) or not s:raise ValueError("empty stroke")
        total+=len(s)
        if total>6000:raise ValueError("too many coordinates")
        for pair in s:
            if not isinstance(pair,list) or len(pair)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e7 for x in pair):raise ValueError("invalid coordinate pair")
    xy=[p for s in strokes for p in s]
    lo=[min(x[i] for x in xy) for i in (0,1)]; hi=[max(x[i] for x in xy) for i in (0,1)]
    den=max(hi[i]-lo[i] for i in (0,1))
    if den<=0:raise ValueError("no stroke extent")
    mid=[(hi[i]+lo[i])/2 for i in (0,1)]
    seg=[]; cumulative=[]; acc=0.
    for s in strokes:
        for a,b in zip(s,s[1:]):
            z=math.hypot(b[0]-a[0], b[1]-a[1])
            if z>0:
                acc+=z; cumulative.append(acc);seg.append((a,b,z))
    if not seg:raise ValueError("no continuous pen-down movement")
    t=[]
    for k in range(64):
        dist=acc*k/63
        idx=min(bisect.bisect_right(cumulative,dist),len(seg)-1)
        a,b,l=seg[idx];p=(dist-(cumulative[idx]-l))/l
        t.append(tuple(min(1.,max(0.,(a[i]+(b[i]-a[i])*p-mid[i])/den+.5)) for i in (0,1)))
    seq=[round(t[i][j]*1000) for i in range(0,64,4) for j in (0,1)]
    grid=[0]*64
    for x,y in t:grid[min(7,int(y*8))*8+min(7,int(x*8))]+=1
    return tuple(seq+[int(math.isqrt(15625*v)) for v in grid])
def read_source(b):
    if sha(b)!=SOURCE:raise ValueError("wrong verified UCI source ZIP")
    with zipfile.ZipFile(io.BytesIO(b)) as z:v=z.read("ujipenchars2.txt")
    if sha(v)!=DATA:raise ValueError("wrong verified UJI data member")
    active=None;out=[];limit=None;st=[]
    def flush():
        if active:
            if limit is None or len(st)!=limit:raise ValueError("source stroke count mismatch")
            ch,g,writer,rep=active
            out.append((ch,g,writer,rep,[list(x) for x in st]))
    for l in v.decode("latin1").splitlines():
        a=l.strip()
        if a.startswith("WORD "):
            flush();st=[];limit=None
            hit=re.fullmatch(r"WORD ([a-z]) ((?:trn|tst)_[A-Za-z0-9_]+)-([0-9]+)",a)
            active=(hit[1],hit[2][:3],hit[2],hit[3]) if hit else None
        elif active and a.startswith("NUMSTROKES "):limit=int(a.split()[1])
        elif active and a.startswith("POINTS "):
            pre,q=a.split("#",1);numbers=list(map(int,q.split()))
            if int(pre.split()[1])*2!=len(numbers):raise ValueError("source coordinate count mismatch")
            st.append([numbers[i:i+2] for i in range(0,len(numbers),2)])
    flush()
    return out
def dist(a,b,w):
    seq=sum((a[i]-b[i])**2 for i in range(32))
    grid=sum((a[i]-b[i])**2 for i in range(32,D))
    return w*seq+grid
def mean(group):
    return tuple(round(sum(x[i] for x in group)/len(group)) for i in range(D))
def fit(rows,n,w):
    out={}
    for c in ALPHABET:
        x=[r[4] for r in rows if r[0]==c]
        if not x:raise ValueError("empty training class")
        q=[mean(x)]
        while len(q)<n:q.append(max(x,key=lambda z:min(dist(z,b,w) for b in q)))
        for _ in range(5):
            groups=[[] for p in q]
            for z in x:
                i=min(range(len(q)),key=lambda k:dist(z,q[k],w));groups[i].append(z)
            q=[mean(g) if g else old for g,old in zip(groups,q)]
        out[c]=q
    return out
def ranks(proto,x,w):
    return sorted((min(dist(x,p,w) for p in v),k) for k,v in proto.items())
def eval_rows(data,proto,w):
    totals=collections.Counter();correct=collections.Counter();top=0
    for k,_,_,_,x in data:
        pred=ranks(proto,x,w)
        totals[k]+=1;correct[k]+=int(k==pred[0][1]);top+=int(k in {r[1] for r in pred[:3]})
    return {"rows":len(data),"correct":sum(correct.values()),"top3":top,
            "per_class":{a:{"correct":correct[a],"rows":totals[a]} for a in ALPHABET}}
def train(b):
    raw=read_source(b)
    trn={x[2] for x in raw if x[1]=="trn"};tst={x[2] for x in raw if x[1]=="tst"}
    if len(trn)!=40 or len(tst)!=20:raise ValueError("official writer counts differ")
    dev=set(sorted(trn,key=lambda x:sha(("InkRelay.dev:"+x).encode()))[:8])
    clean=[]; seen=set();dup=0
    for k,g,u,r,st in raw:
        z=(u,r,k)
        if z in seen:raise ValueError("duplicate source character sample id")
        seen.add(z);clean.append((k,g,u,r,points(st)))
    a=[x for x in clean if x[1]=="trn" and x[2] not in dev]
    v=[x for x in clean if x[2] in dev]
    h=[x for x in clean if x[1]=="tst"]
    keys={x[4] for x in a}; v0=len(v);v=[r for r in v if r[4] not in keys];keys.update(x[4] for x in v)
    h0=len(h);h=[r for r in h if r[4] not in keys]
    cand=[]
    for n,w in ((1,0),(1,1),(2,1),(3,1),(2,3),(3,3)):
        p=fit(a,n,w);q=eval_rows(v,p,w)
        cand.append({"centers":n,"trajectory_weight":w,"rows":q["rows"],"correct":q["correct"],"top3":q["top3"]})
    best=max(cand,key=lambda r:(r["correct"],r["top3"],-r["centers"],-r["trajectory_weight"]))
    training=a+v;p=fit(training,best["centers"],best["trajectory_weight"]);base=fit(training,1,0)
    w={"schema":"inkrelay.v1","attribution":CREDIT,"source_sha256":DATA,"centers":best["centers"],"trajectory_weight":best["trajectory_weight"],"prototypes":p}
    e={"dataset_raw_lowercase_rows":len(raw),"fit_writer_count":32,"development_writer_count":8,"holdout_writer_count":20,
       "fit_before_selection_rows":len(a),"fit_after_selection_rows":len(training),"development_feature_repeats_excluded":v0-len(v),
       "holdout_feature_repeats_excluded":h0-len(h),"development":cand,"selected":best,
       "holdout_sha256":sha(("".join(j([k,g,u,r,x]) for k,g,u,r,x in h)).encode()),
       "holdout":{"model":eval_rows(h,p,best["trajectory_weight"]),"occupancy_centroid":eval_rows(h,base,0)}}
    return w,e,raw
def validate(w):
    if w.get("schema")!="inkrelay.v1" or w.get("attribution")!=CREDIT or w.get("source_sha256")!=DATA or w.get("trajectory_weight") not in (0,1,3) or w.get("centers") not in (1,2,3) or set(w["prototypes"])!=set(ALPHABET):raise ValueError("unexpected weights metadata")
    for v in w["prototypes"].values():
        if len(v)!=w["centers"] or any(len(p)!=D or any(type(q) is not int or not 0<=q<=1000 for q in p) for p in v):raise ValueError("invalid learned prototypes")
    return w
def readout(q,w):
    if not isinstance(q,dict) or set(q)!={"samples"} or not isinstance(q.get("samples"),list) or not 1<=len(q["samples"])<=200:raise ValueError("expected up to 200 samples")
    seen=set();rows=[]
    for sample in q["samples"]:
        if not isinstance(sample,dict) or set(sample)!={"id","strokes"}:raise ValueError("expected id and strokes per sample")
        tag=sample["id"]
        if not isinstance(tag,str) or len(tag)>80 or not tag.strip() or tag in seen:raise ValueError("invalid or repeated sample id")
        seen.add(tag);s=sample["strokes"]
        r=ranks(w["prototypes"],points(s),w["trajectory_weight"])
        gap=(r[1][0]-r[0][0])/max(r[1][0],1)
        rows.append({"id":tag,"suggestion":r[0][1],"alternatives":[k for _,k in r[1:3]],"relative_gap":round(gap,8),"review":gap<.12})
    return {"lowercase_preview":"".join("[?]" if r["review"] else r["suggestion"] for r in rows),"samples":rows}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest="cmd",required=True)
    s=sub.add_parser("read");s.add_argument("input",type=Path);s.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    s=sub.add_parser("train");s.add_argument("input",type=Path);s.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="read":
            w=validate(json.loads(a.weights.read_text(encoding="utf-8")));r=readout(json.loads(a.input.read_text(encoding="utf-8")),w)
        else:
            w,r,_=train(a.input.read_bytes());a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,KeyError,TypeError,OSError,OverflowError,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
