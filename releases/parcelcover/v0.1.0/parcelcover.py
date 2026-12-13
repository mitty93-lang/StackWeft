"""Review urban land-cover segment measurements without a mapping service."""
import argparse,collections,csv,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
ZIP="277a27000a4a4b593f655595b92904ccb30ece48b8bb2a35cf5d3854d7204f79"
SOURCES={"training.csv":"b4b6e7333acee92c90e290bb10879d993626b1d6a695487bc8f3b48846af052f","testing.csv":"23d16543928c78a2b54bfff3a7d2260723115dc4e9e1c62ad4a946e6f53e55dd"}
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
def canon(v):
    if isinstance(v,dict): return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)): return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def parse(t,header=None,labels=None,require_labels=False):
    r=csv.reader(io.StringIO(t),strict=True);cols=next(r,[])
    labeled=bool(cols and cols[0].lower()=="class")
    names=cols[1:] if labeled else cols
    if len(names)!=147 or len(set(names))!=147 or not all(names) or (header is not None and names!=header):
        raise ValueError("unexpected ordered aerial feature header")
    if require_labels and not labeled: raise ValueError("official training/test CSV needs class column")
    rows=[]
    for i,v in enumerate(r,2):
        if not any(v): continue
        if len(v)!=len(cols): raise ValueError(f"wrong column count on line {i}")
        y=v[0].strip().lower() if labeled else None
        if labeled and (not y or (labels is not None and y not in labels)): raise ValueError(f"unknown class on line {i}")
        x=tuple(float(q) for q in (v[1:] if labeled else v))
        if not all(map(math.isfinite,x)): raise ValueError(f"nonfinite value on line {i}")
        rows.append((i,x,y))
    if not rows: raise ValueError("no measurement records")
    return names,rows
def source(b):
    if sha(b)!=ZIP: raise ValueError("archive does not match pinned UCI release")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        result=[]
        for n,h in SOURCES.items():
            r=z.read("urban+land+cover/"+n)
            if sha(r)!=h: raise ValueError("official split bytes changed")
            result.append(r.decode("utf-8"))
    return result
def grouped(rows):
    by=collections.defaultdict(list)
    for r in rows:by[r[1]].append(r)
    clean=[v[0] for v in by.values() if len({r[2] for r in v})==1]
    conflicting=sum(len(v) for v in by.values() if len({r[2] for r in v})>1)
    return clean,conflicting,len(rows)-len(clean)-conflicting
def fit(rows,k,mix):
    vectors=[r[1] for r in rows]; classes=sorted({y for _,_,y in rows})
    columns=list(zip(*vectors)); std=[statistics.pstdev(v) or 1. for v in columns]
    centers=[statistics.mean(v) for v in columns]
    bucket={y:[r[1] for r in rows if r[2]==y] for y in classes}
    by={y:list(zip(*bucket[y])) for y in classes}
    mus={y:[statistics.mean(v) for v in by[y]] for y in classes}
    vs={y:[statistics.pvariance(v) for v in by[y]] for y in classes}
    def ratio(i):
        between=math.fsum(len(bucket[y])*(mus[y][i]-centers[i])**2 for y in classes)
        within=math.fsum(len(bucket[y])*vs[y][i] for y in classes)
        return between/(within+1e-12*max(1.,std[i]**2))
    order=sorted(range(len(columns)),key=lambda i:(-ratio(i),i))[:k] if k<len(columns) else list(range(len(columns)))
    mb={}
    for y in classes:
        var=[max(.025*(std[i]**2),mix*vs[y][i]+(1-mix)*std[i]**2) for i in order]
        denom=[1/v for v in var]
        bias=math.fsum(math.log(v/(std[i]**2)) for i,v in zip(order,var))
        mb[y]={"center":[mus[y][i] for i in order],"invvar":denom,"bias":bias}
    return {"indices":order,"classes":mb,"bounds":[[min(columns[i]),max(columns[i])] for i in order],"mix":mix}
def rank(model,x):
    selected=[x[i] for i in model["indices"]]
    def score(m):
        return (m["bias"]+math.fsum((v-a)**2*w for v,a,w in zip(selected,m["center"],m["invvar"])))/len(selected)
    z=sorted((score(m),y) for y,m in model["classes"].items())
    f=sum(not (u<=v<=w) for v,(u,w) in zip(selected,model["bounds"]))
    gap=z[1][0]-z[0][0]
    return z[0][1],round(gap,8),f
def evaluate(rows,fn,classes):
    mat={y:{z:0 for z in classes} for y in classes}
    for _,x,y in rows:mat[y][fn(x)]+=1
    good=sum(mat[y][y] for y in classes)
    def f(y):
        d=sum(mat[y].values())+sum(mat[z][y] for z in classes)
        return 2*mat[y][y]/d if d else 0
    return {"rows":len(rows),"correct":good,"macro_f1":round(statistics.mean(f(y) for y in classes),8),"confusion":mat}
def fprint(r):return sha(j(list(r[1])).encode())
def train(ts):
    names,raw=parse(ts[0],require_labels=True)
    labels=sorted({y for _,_,y in raw})
    if len(labels)!=9: raise ValueError("expected nine official classes")
    _,hold=parse(ts[1],names,labels,True)
    learn,conflict,dup=grouped(raw)
    trainkeys={r[1] for r in raw}
    holdok=[r for r in hold if r[1] not in trainkeys]
    a=[];v=[]
    for y in labels:
        d=sorted((r for r in learn if r[2]==y),key=fprint)
        cut=max(1,len(d)//4);a+=d[cut:];v+=d[:cut]
    if len(holdok)<1 or min(map(len,(a,v)))<1: raise ValueError("no independent score set")
    trials=[]
    for k in (12,24,48,96,147):
        for mix in (0,.35,.7):
            m=fit(a,k,mix);q=evaluate(v,lambda x:rank(m,x)[0],labels)
            trials.append({"k":k,"mix":mix,"correct":q["correct"],"macro_f1":q["macro_f1"]})
    best=max(trials,key=lambda q:(q["macro_f1"],q["correct"],-q["k"],-q["mix"]))
    final=fit(learn,best["k"],best["mix"]);simple=fit(learn,147,0)
    majority=sorted(labels,key=lambda y:(-sum(r[2]==y for r in learn),y))[0]
    def ident(r):
        return sha(("\n".join(fprint(v)+":"+v[2] for v in r)+"\n").encode())
    e={"raw_train_rows":len(raw),"raw_official_holdout_rows":len(hold),"cross_split_exact_removed":len(hold)-len(holdok),"train_conflicts_quarantined":conflict,"train_repeats_removed":dup,
       "split":{"fit_before_validation":len(a),"validation":len(v),"fit_after_selection":len(learn),"validation_sha256":ident(v),"holdout_sha256":ident(holdok)},
       "validation_candidates":trials,"selected":best,"holdout":{"model":evaluate(holdok,lambda x:rank(final,x)[0],labels),
        "centroid":evaluate(holdok,lambda x:rank(simple,x)[0],labels),"majority":evaluate(holdok,lambda x:majority,labels)}}
    return {"schema":"parcelcover.1","attribution":CREDIT,"dataset":ZIP,"features":names,"model":final},e
def validate(w):
    if w.get("schema")!="parcelcover.1" or w.get("attribution")!=CREDIT or w.get("dataset")!=ZIP or len(w.get("features",[]))!=147 or len(set(w["features"]))!=147: raise ValueError("invalid model contract")
    ok=lambda x:type(x) in (int,float) and math.isfinite(x)
    for key in ("model",):
        m=w[key]; idx=m["indices"];n=len(idx)
        if not n or len(set(idx))!=n or any(type(i) is not int or not 0<=i<147 for i in idx) or len(m["classes"])!=9 or len(m["bounds"])!=n:
            raise ValueError("invalid classifier configuration")
        if any(len(b)!=2 or not all(map(ok,b)) or b[0]>b[1] for b in m["bounds"]): raise ValueError("invalid ranges")
        for q in m["classes"].values():
            if not ok(q["bias"]) or any(len(q[k])!=n or not all(map(ok,q[k])) for k in ("center","invvar")) or any(y<=0 for y in q["invvar"]): raise ValueError("invalid prototype")
    return w
def inventory(rows,w,margin):
    if not 0<=margin<=5: raise ValueError("margin must be between 0 and 5")
    seen=collections.Counter(x for _,x,_ in rows);result=[];counts={y:0 for y in w["model"]["classes"]}
    for i,x,y in rows:
        label,gap,out=rank(w["model"],x)
        flags=[]
        if seen[x]>1:flags.append("repeated_measurements")
        if gap<margin:flags.append("small_score_gap")
        if out>max(0,len(w["model"]["indices"])//4):flags.append("many_outside_training_ranges")
        if not flags:counts[label]+=1
        result.append({"csv_line":i,"suggested_class":label,"score_gap":gap,"out_of_range_features":out,"reference_class":y,"review_reasons":flags})
    return {"rows":len(rows),"accepted_rows":sum(counts.values()),"review_rows":len(rows)-sum(counts.values()),"accepted_class_counts":counts,"segments":result}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest="mode",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--margin",type=float,default=.08);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.mode=="train":
            w,e=train(source(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",e)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
            result=e
        else:
            w=validate(json.loads(a.weights.read_text(encoding="utf-8")))
            _,r=parse(a.input.read_text(encoding="utf-8"),w["features"],list(w["model"]["classes"]))
            result=inventory(r,w,a.margin)
        print(j(result),end="");return 0
    except (ValueError,OSError,TypeError,OverflowError,KeyError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
