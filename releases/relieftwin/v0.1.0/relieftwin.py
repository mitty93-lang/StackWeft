"""Fit and inspect a local elevation surface from historic survey-derived points."""
import argparse,collections,hashlib,heapq,io,json,math,statistics,zipfile
from pathlib import Path
SOURCE="f68d145d85ea5df3e26bb0c218fe6789ab634786b7a67e16c0fc1a3efe5ac2a6"
RAW="d83303a61dc3c9d0842df2c7e5b496ec29aafa2080a430253acb8411cae789dc"
CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
G=100; BLOCK=20; RANGE=3.; MINCELL=8
def j(v):return json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+"\n"
def sha(v):return hashlib.sha256(v).hexdigest()
def point(o):
    n=lambda x:type(x) in (float,int) and math.isfinite(x)
    if not isinstance(o,list) or len(o)!=2 or not all(map(n,o)) or not -180<=o[0]<=180 or not -90<=o[1]<=90:
        raise ValueError("expected finite [longitude, latitude] degrees")
    return tuple(o)
def bucket(x,y,scale):return math.floor(x*scale),math.floor(y*scale)
def part(tile):
    p=int.from_bytes(hashlib.sha256(f"relieftwin-v1:{tile[0]},{tile[1]}".encode()).digest()[:4],"big")%10
    return "test" if p in (0,1) else "development" if p in (2,3) else "train"
def source(b):
    if sha(b)!=SOURCE:raise ValueError("wrong UCI source archive")
    with zipfile.ZipFile(io.BytesIO(b)) as z:r=z.read("3D_spatial_network.txt")
    if sha(r)!=RAW:raise ValueError("wrong UCI data member")
    rows=[]
    for i,l in enumerate(r.splitlines(),1):
        if not l.strip():continue
        _,a,b,c=l.split(b",");x,y,v=float(a),float(b),float(c)
        if not (math.isfinite(x) and math.isfinite(y) and math.isfinite(v)):raise ValueError("nonfinite historic point")
        rows.append((i,x,y,v))
    return rows
def support(data):
    a=collections.defaultdict(list)
    for _,x,y,v in data:a[bucket(x,y,G)].append(v)
    return {f"{x},{y}":[round(statistics.mean(z),4),len(z)] for (x,y),z in sorted(a.items()) if len(z)>=MINCELL}
def km2(x,y,a,b):
    return (111.2*(b-y))**2+(111.2*math.cos(math.radians((b+y)/2))*(a-x))**2
def near(cells,x,y,k=12):
    a,b=bucket(x,y,G)
    # Valid only in the dataset's latitude band; an enclosing grid search is used.
    pool=[]
    for i in range(a-6,a+7):
        for l in range(b-4,b+5):
            v=cells.get(f"{i},{l}")
            if v is None:continue
            d=km2(x,y,(i+.5)/G,(l+.5)/G)
            if d<=RANGE**2:pool.append((d,i,l,v[0]))
    return heapq.nsmallest(k,pool)
def estimate(n,k,p):
    p=p/2
    weights=[((max(r[0],.04))**(-p),r[-1]) for r in n[:k]]
    return math.fsum(a*b for a,b in weights)/math.fsum(a for a,_ in weights)
def score(z,p):
    e=[p(n)-v for _,n,v in z]
    return {"rows":len(e),"mae_m":round(statistics.mean(map(abs,e)),7),"rmse_m":round(math.sqrt(statistics.mean(q*q for q in e)),7)}
def sample(rows,cells):
    o=[]
    for i,x,y,v in rows:
        if i%11==0:o.append((i,near(cells,x,y),v))
    return o
def train(rows):
    cache={};groups=collections.defaultdict(list);tiles=collections.defaultdict(set)
    for row in rows:
        i,x,y,v=row;t=bucket(x,y,BLOCK);p=cache.setdefault(t,part(t))
        groups[p].append(row);tiles[p].add(t)
    a=groups["train"];v=groups["development"];t=groups["test"]
    va=sample(v,support(a));covered=[x for x in va if len(x[1])>=3]
    trials=[]
    for k,p in ((3,1),(3,2),(6,1),(6,2),(8,2),(8,3),(12,2)):
        trials.append({"neighbors":k,"power":p,**score(covered,lambda n:estimate(n,k,p))})
    best=min(trials,key=lambda z:(z["mae_m"],z["neighbors"],z["power"]))
    cells=support(a+v);test=sample(t,cells);covered_test=[x for x in test if len(x[1])>=3]
    mu=statistics.mean(r[-1] for r in a+v)
    bounds=[[min(r[i] for r in a+v),max(r[i] for r in a+v)] for i in (1,2)]
    w={"schema":"relieftwin.v1","attribution":CREDIT,"source_member_sha256":RAW,"cell_size_degrees":.01,"min_cell_observations":MINCELL,
       "neighbors":best["neighbors"],"power":best["power"],"cells":cells,"bounds":bounds,"max_support_km":RANGE}
    e={"raw_rows":len(rows),"cell_count":len(cells),"tiles":{p:len(s) for p,s in tiles.items()},"source_split_rows":{p:len(s) for p,s in groups.items()},
       "validation_sampled":len(va),"validation_supported":len(covered),"validation_candidates":trials,"selected":best,
       "holdout_sampled":len(test),"holdout_supported":len(covered_test),"holdout_sha256":sha(("".join(j([i,v]) for i,_,v in test)).encode()),
       "holdout":{"model":score(covered_test,lambda n:estimate(n,best["neighbors"],best["power"])),
                  "nearest_cell":score(covered_test,lambda n:n[0][-1]),"global_mean":score(covered_test,lambda n:mu)}}
    return w,e
def validate(w):
    if w.get("schema")!="relieftwin.v1" or w.get("attribution")!=CREDIT or w.get("source_member_sha256")!=RAW or w.get("cell_size_degrees")!=.01 or w.get("max_support_km")!=RANGE or w.get("min_cell_observations")!=MINCELL:raise ValueError("invalid source or model metadata")
    good=lambda x:type(x) in (int,float) and math.isfinite(x)
    if w["neighbors"] not in (3,6,8,12) or w["power"] not in (1,2,3) or not w["cells"] or len(w["bounds"])!=2 or any(len(x)!=2 or not all(map(good,x)) or x[0]>x[1] for x in w["bounds"]):raise ValueError("invalid model bounds")
    for name,s in w["cells"].items():
        try:a,b=map(int,name.split(","))
        except ValueError:raise ValueError("invalid cell identity") from None
        if not -18000<=a<=18000 or not -9000<=b<=9000 or len(s)!=2 or not good(s[0]) or type(s[1]) is not int or s[1]<MINCELL:raise ValueError("invalid trained cell")
    return w
def profile(q,w):
    if not isinstance(q,dict) or set(q)!={"points"} or not isinstance(q["points"],list) or not 1<=len(q["points"])<=200:raise ValueError("expected one to 200 ordered points")
    out=[];prev=None;last=None;total=0.
    for z in q["points"]:
        x,y=point(z);current=None;ng=[]
        if all(a<=v<=b for v,(a,b) in zip((x,y),w["bounds"])):
            ng=near(w["cells"],x,y)
            if len(ng)>=3:current=estimate(ng,w["neighbors"],w["power"])
        dx=math.sqrt(km2(*prev,x,y)) if prev is not None else None
        if dx is not None:total+=dx
        pct=(current-last)/dx/10 if dx is not None and .01<=dx<=3 and current is not None and last is not None else None
        out.append({"longitude":x,"latitude":y,"estimated_elevation_m":round(current,5) if current is not None else None,
                    "local_cells":len(ng),"distance_from_first_km":round(total,7),"estimated_segment_grade_percent":round(pct,6) if pct is not None else None,
                    "review":None if current is not None else "no local fitted support"})
        prev=x,y;last=current
    return {"points":out,"estimated_count":sum(r["estimated_elevation_m"] is not None for r in out)}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    q=s.add_parser("profile");q.add_argument("input",type=Path);q.add_argument("--weights",type=Path,default=Path(__file__).resolve().parent/"verified-run/weights.json")
    q=s.add_parser("train");q.add_argument("input",type=Path);q.add_argument("--out",type=Path,required=True)
    a=p.parse_args(argv)
    try:
        if a.cmd=="profile":r=profile(json.loads(a.input.read_text(encoding="utf-8")),validate(json.loads(a.weights.read_text(encoding="utf-8"))))
        else:
            w,r=train(source(a.input.read_bytes()));a.out.mkdir(parents=True,exist_ok=True)
            for n,v in (("weights",w),("evaluation",r)):(a.out/(n+".json")).write_text(j(v),encoding="utf-8")
        print(j(r),end="");return 0
    except (ValueError,TypeError,KeyError,OverflowError,OSError,zipfile.BadZipFile) as e:p.exit(2,f"error: {e}\n")
if __name__=="__main__":raise SystemExit(main())
