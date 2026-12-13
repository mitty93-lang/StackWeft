"""Offline aggregate course-traffic audit and next-week planning model."""
import argparse,collections,csv,hashlib,io,json,math,statistics,zipfile
from pathlib import Path
ZIP="f2ed1902616c1fe8d2824d872c0b7d2d72be435bf0124d077044fe4be2c6d3e4"
RAW="52668253d876c5becbcb72185977152700cecab2942aca807fecc3dd54b937f0"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
HEADER=["course","presentation","day","clicks"]
LIMIT=210
def canon(v):
    if isinstance(v,dict):return {k:canon(x) for k,x in v.items()}
    if isinstance(v,(list,tuple)):return [canon(x) for x in v]
    return int(v) if type(v) is float and v.is_integer() else v
def j(v):return json.dumps(canon(v),sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def aggregate(b):
    if sha(b)!=ZIP:raise ValueError("wrong original OULAD ZIP")
    out=collections.defaultdict(collections.Counter);digest=hashlib.sha256()
    with zipfile.ZipFile(io.BytesIO(b)) as z,z.open("studentVle.csv") as f:
        h=f.readline();digest.update(h)
        columns=next(csv.reader([h.decode().strip()]))
        if columns!=["code_module","code_presentation","id_student","id_site","date","sum_click"]:raise ValueError("unexpected source clickstream columns")
        for l in f:
            digest.update(l)
            # Discard the two raw identifier columns; train only on course totals.
            a,b,_,_,day,clicks=l.split(b",")
            d=int(day.strip(b'"'))
            if 0<=d<LIMIT:out[a.strip(b'"'),b.strip(b'"')][d]+=int(clicks.strip().strip(b'"'))
    if digest.hexdigest()!=RAW:raise ValueError("wrong original clickstream member")
    return {(a.decode(),b.decode()):dict(v) for (a,b),v in sorted(out.items())}
def parse(t):
    r=csv.reader(io.StringIO(t),strict=True)
    if next(r,[])!=HEADER:raise ValueError("expected only course,presentation,day,clicks aggregate fields")
    out={}
    for i,row in enumerate(r,2):
        if not any(row):continue
        if len(row)!=4:raise ValueError(f"column mismatch on line {i}")
        a,b,day,clicks=row
        if not a.strip() or not b.strip() or len(a)>50 or len(b)>50:raise ValueError(f"invalid course label on line {i}")
        d=int(day);n=int(clicks)
        if d<0 or d>=LIMIT or n<0 or n>1_000_000_000:raise ValueError(f"day or click count outside contract on line {i}")
        g=out.setdefault((a,b),{})
        if d in g:raise ValueError(f"duplicate daily aggregate on line {i}")
        g[d]=n
    if not out:raise ValueError("no aggregates")
    return out
def weekly(g):
    n=max(g)//7+1
    return [sum(g[d] for d in range(k*7,k*7+7)) if all(d in g for d in range(k*7,k*7+7)) else None for k in range(n)]
def vector(seq,kind):
    w=len(seq);a,b=seq[-1],seq[-2]
    core=[math.log1p(a),math.log1p(b),math.log1p(statistics.mean(seq))]
    if kind=="levels":return core
    if kind=="phase":return core+[math.log1p(w),math.sin(math.tau*w/4),math.cos(math.tau*w/4)]
    raise ValueError("unknown feature recipe")
def solve(a,b):
    a=[r[:]+[q] for r,q in zip(a,b)];n=len(a)
    for i in range(n):
        k=max(range(i,n),key=lambda k:abs(a[k][i]));a[k],a[i]=a[i],a[k];p=a[i][i]
        if abs(p)<1e-12:raise ValueError("degenerate regression")
        a[i]=[v/p for v in a[i]]
        for k in range(n):
            if k!=i:
                q=a[k][i];a[k]=[x-q*y for x,y in zip(a[k],a[i])]
    return [r[-1] for r in a]
def fit(a,kind,alpha):
    x=[vector(seq,kind) for _,_,seq,_ in a];y=[math.log1p(v) for _,_,_,v in a]
    col=list(zip(*x));avg=[statistics.mean(c) for c in col];std=[statistics.pstdev(c) or 1. for c in col];off=statistics.mean(y);p=len(col)
    q=[[(v-m)/s for v,m,s in zip(row,avg,std)] for row in x]
    mat=[[math.fsum(r[i]*r[k] for r in q)+(alpha if i==k else 0.) for k in range(p)] for i in range(p)]
    vec=[math.fsum(r[i]*(u-off) for r,u in zip(q,y)) for i in range(p)]
    return {"kind":kind,"alpha":alpha,"offset":off,"mean":avg,"scale":std,"coeff":solve(mat,vec)}
def predict(m,seq):
    x=vector(seq,m["kind"]);q=m["offset"]+math.fsum(c*(v-a)/s for c,v,a,s in zip(m["coeff"],x,m["mean"],m["scale"]))
    return math.expm1(max(0,min(30,q)))
def examples(data):
    out=[]
    for (c,p),g in sorted(data.items()):
        v=weekly(g)
        for k in range(2,len(v)):
            if None not in v[:k+1]:out.append(((c,p),k,v[:k],v[k]))
    return out
def score(data,f):
    err=[f(s)-v for _,_,s,v in data]
    return {"rows":len(data),"mae":round(statistics.mean(map(abs,err)),7),"rmse":round(math.sqrt(statistics.mean(k*k for k in err)),7),"mean_error":round(statistics.mean(err),7)}
def train(data):
    all=examples(data)
    a=[v for v in all if v[0][1] in ("2013B","2013J")];dst=[v for v in all if v[0][1]=="2014B"];h=[v for v in all if v[0][1]=="2014J"]
    if not all or not a or not dst or not h:raise ValueError("missing one or more whole-presentation sets")
    candidates=[]
    for kind in ("levels","phase"):
        for alpha in (1,8,24):
            m=fit(a,kind,alpha);candidates.append({"kind":kind,"alpha":alpha,**score(dst,lambda s:predict(m,s))})
    best=min(candidates,key=lambda r:r["mae"]);m=fit(a+dst,best["kind"],best["alpha"])
    def split(z):
        return {"rows":len(z),"runs":sorted({"/".join(g) for g,_,_,_ in z}),"targets_sha256":sha(("".join(j([g,k,y]) for g,k,_,y in z)).encode())}
    e={"source_course_presentations":len(data),"splits":{"train":split(a),"development":split(dst),"holdout":split(h)},"fit_rows":len(a+dst),"candidates":candidates,"selected":best,
       "holdout":{"model":score(h,lambda s:predict(m,s)),"previous_week":score(h,lambda s:s[-1]),"prior_two_average":score(h,lambda s:statistics.mean(s[-2:]))}}
    return {"schema":"coursepulse.v1","attribution":CREDIT,"dataset_sha256":RAW,"model":m},e
def validate(w):
    if w.get("schema")!="coursepulse.v1" or w.get("attribution")!=CREDIT or w.get("dataset_sha256")!=RAW:raise ValueError("invalid model identifiers")
    m=w["model"];n={"levels":3,"phase":6}.get(m["kind"])
    good=lambda x:type(x) in (int,float) and math.isfinite(x)
    if not n or not good(m["offset"]) or any(len(m[k])!=n or not all(map(good,m[k])) for k in ("mean","scale","coeff")) or any(s<=0 for s in m["scale"]):raise ValueError("invalid model coefficients")
    return w
def audit(data,w,issue=None):
    records=[]
    for (a,b),v in sorted(data.items()):
        end=max(v)//7 if issue is None else issue
        if end<0 or end>=29:raise ValueError("issue week must be between 0 and 28")
        # Never count or use records after the selected issue.
        g={d:q for d,q in v.items() if d<=end*7+6}; seq=weekly(g) if g else []
        holes=[d for d in range(7*(end+1)) if d not in g]
        if not holes and len(seq)>=2:
            f=round(predict(w["model"],seq),6);base=seq[-1];recent=round(statistics.mean(seq[-2:]),6)
        else:f=base=recent=None
        records.append({"course":a,"presentation":b,"as_of_week":end,"target_week":end+1,"missing_days":holes,
                        "complete_weekly_totals":seq,"modeled_clicks":f,"previous_week":base,"prior_two_average":recent})
    return {"course_presentations":len(records),"forecasts":sum(r["modeled_clicks"] is not None for r in records),"records":records}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("audit");q.add_argument("input",type=Path);q.add_argument("--issue",type=int);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="audit":r=audit(parse(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))),a.issue)
        else:
            w,r=train(aggregate(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,TypeError,KeyError,OSError,OverflowError,csv.Error,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
