"""Route historical Kepler rows to a proposed disposition or a human review queue."""
import argparse, hashlib, json, math
from collections import Counter
from fractions import Fraction
from pathlib import Path
import transitbench as b
import transit_tree as t

ROOT=Path(__file__).resolve().parent
POLICY=ROOT/"evidence/triage-weights.json"
SCHEMA="transitbench-selective-disposition-v1"
TARGET=Fraction(9,10)
MIN_SIDE=30
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def models():
    w=b.read(t.BASE);b.validate(w)
    tr=t.validate(b.read(t.WEIGHTS),w)
    return w,tr
def support(w,row):
    return not b.eligible(row) and all(a-1e-8<=v<=z+1e-8 for v,(a,z) in zip(b.features(row),w["ranges"]))
def fitted_bins(pairs):
    """Pool adjacent out-of-order groups after grouping equal scores."""
    groups={}
    for score,label in pairs:
        a,z=groups.get(score,(0,0));groups[score]=(a+label,z+1)
    grouped=[]
    for score,(yes,n) in sorted(groups.items()):
        grouped.append([score,yes,n])
        while len(grouped)>1 and Fraction(grouped[-2][1],grouped[-2][2])>Fraction(grouped[-1][1],grouped[-1][2]):
            m,y,n=grouped.pop()
            _,a,z=grouped.pop()
            grouped.append([m,y+a,n+z])
    return grouped
def probability(bins,score):
    for top,yes,n in bins:
        if score<=top:return Fraction(yes,n)
    return Fraction(bins[-1][1],bins[-1][2])
def gates(pairs,bins):
    scores=[(probability(bins,s),y) for s,y in pairs]
    distinct=sorted({p for p,_ in scores})
    def one(side):
        out=[]
        for edge in distinct:
            accepted=[y==side for p,y in scores if (p>=edge if side else p<=edge)]
            n=len(accepted);v=sum(accepted)
            if n>=MIN_SIDE and Fraction(v,n)>=TARGET:
                out.append((n,v,edge))
        return max(out,key=lambda x:(x[0],x[1],x[2] if side else -x[2])) if out else None
    left,right=one(0),one(1)
    if left and right and left[2]>=right[2]:raise ValueError("fitted routes overlap")
    def encode(row):
        return None if row is None else [row[2].numerator,row[2].denominator,row[0],row[1]]
    return [encode(left),encode(right)]
def check(policy):
    if type(policy) is not dict or set(policy)!={"schema","author","source_sha256","tree_sha256","baseline_sha256","bins","routes"} or (
      policy["schema"],policy["author"],policy["source_sha256"],policy["tree_sha256"],policy["baseline_sha256"]
      )!=(SCHEMA,b.OWNER,b.PIN,sha(t.WEIGHTS),sha(t.BASE)):
        raise ValueError("policy, lineage or weights mismatch")
    bins=policy["bins"];prior=(-1,Fraction(-1,1))
    if type(bins) is not list or not 1<=len(bins)<=32:raise ValueError("invalid policy bin count")
    for br in bins:
        if type(br) is not list or len(br)!=3:raise ValueError("bad policy bin")
        edge,yes,n=br
        if type(edge) not in (float,int) or not math.isfinite(edge) or not prior[0]<edge<=1 or type(yes) is not int or type(n) is not int or not 0<=yes<=n or not 1<=n<=8054:
            raise ValueError("bad bounded policy bin")
        v=Fraction(yes,n)
        if v<prior[1]:raise ValueError("nonmonotone policy")
        prior=(edge,v)
    paths=policy["routes"]
    if type(paths) is not list or len(paths)!=2:raise ValueError("invalid class policy")
    ends=[]
    for r in paths:
        if r is None:ends.append(None);continue
        if type(r) is not list or len(r)!=4 or any(type(x) is not int for x in r):raise ValueError("bad class route")
        k,d,n,h=r
        if not 0<=k<=d or d<=0 or not MIN_SIDE<=n<=8054 or not 0<=h<=n or Fraction(h,n)<TARGET:
            raise ValueError("invalid class route evidence")
        ends.append(Fraction(k,d))
    if all(x is not None for x in ends) and ends[0]>=ends[1]:raise ValueError("overlapping class routes")
    return policy
def route(p,v):
    for idx,decision in ((0,"false_positive_like"),(1,"candidate_like")):
        if p["routes"][idx] is not None:
            cut=Fraction(*p["routes"][idx][:2])
            if (v<=cut if idx==0 else v>=cut):return decision
    return "review"
def aggregate(p,pairs):
    scores=[(s,y,route(p,probability(p["bins"],s))) for s,y in pairs]
    bins={}
    for side,name in enumerate(("false_positive_like","candidate_like")):
        rows=[int(y==side) for _,y,decision in scores if decision==name]
        bins[name]={"rows":len(rows),"correct":sum(rows)}
    return {"rows":len(scores),"review":sum(z=="review" for _,_,z in scores),"labels_proposed":len(scores)-sum(z=="review" for _,_,z in scores),
            "classes":bins}
def qualify(source,out):
    w,tr=models()
    rows,_=b.source(source)
    part={k:[q for q in rows if b.fold(q[0]["kepid"])==k] for k in ("fit","dev","test")}
    usable={k:[q for q in x if support(w,q[0])] for k,x in part.items()}
    scores={k:[(t.infer(tr,r)[0],y) for r,y in x] for k,x in usable.items()}
    bins=fitted_bins(scores["dev"])
    p=check(dict(schema=SCHEMA,author=b.OWNER,source_sha256=b.PIN,tree_sha256=sha(t.WEIGHTS),baseline_sha256=sha(t.BASE),bins=bins,routes=gates(scores["dev"],bins)))
    out.mkdir();b.once(out/"triage-weights.json",p)
    split=[{r["kepid"] for r,_ in part[k]} for k in part]
    assert not any(split[i]&split[j] for i,j in ((0,1),(0,2),(1,2)))
    hold=aggregate(p,scores["test"])
    dev=aggregate(p,scores["dev"])
    tree=b.metric(usable["test"],[s for s,y in scores["test"]],tr["threshold"])
    audit={"author":b.OWNER,"source_sha256":b.PIN,"matched_host_disjoint":True,"policy_sha256":b.sha(p),
           "target_dev_empirical_precision":[9,10],"minimum_dev_class_rows":MIN_SIDE,
           "dev":dev,"holdout":hold,"always_decide_tree":tree,"holdout_row_sha256":b.sha(usable["test"]),
           "dev_scope":"original development split, exact score-leaf grouping and isotonic pooling",
           "method":"maximize development accepted cases per class under distinct routes","default_changed":False}
    b.once(out/"triage-evaluation.json",audit)
    b.once(out/"triage-example.json",review(p,b.read(ROOT/"verified-run/example.json")))
    return audit
def review(p,doc):
    w,tr=models();original=t.review(w,tr,doc);queue=[];proposals=[]
    for row in original["objects"]:
        score=row["tree_score"]
        z=None if score is None else probability(p["bins"],score)
        result="review" if z is None else route(p,z)
        entry={"object_sha256":row["object_sha256"],"kepoi_name":row["kepoi_name"],"routing":result,
               "original_tree_disposition":row["tree_status"],"calibration":None if z is None else [z.numerator,z.denominator],
               "reason":row["tree_status"] if z is None else ("between_class_routes" if result=="review" else "qualified_development_route")}
        (queue if result=="review" else proposals).append(entry)
    return {"schema":"transitbench-review-queue-v1","batch_sha256":b.sha(doc),"policy_sha256":b.sha(p),
      "author":b.OWNER,"purpose":"historical archive label comparison","review_queue":queue,"proposed_archive_labels":proposals}
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    sp=ap.add_subparsers(dest="mode",required=True)
    f=sp.add_parser("fit");f.add_argument("source");f.add_argument("directory",type=Path)
    for mode in ("queue","verify"):
        q=sp.add_parser(mode);q.add_argument("batch");q.add_argument("policy_sha256")
        if mode=="queue":q.add_argument("--out")
        else:q.add_argument("receipt")
    a=ap.parse_args()
    try:
        if a.mode=="fit":out=qualify(a.source,a.directory)
        else:
            with POLICY.open("rb") as f: data=f.read(8193)
            if len(data)>8192 or hashlib.sha256(data).hexdigest()!=a.policy_sha256:raise ValueError("independent exact policy pin required")
            p=check(json.loads(data,object_pairs_hook=b.hook))
            out=review(p,b.read(a.batch))
            if a.mode=="verify":
                if b.read(a.receipt)!=out:raise ValueError("receipt differs from exact replay")
                out={"report_verified":True,"receipt_sha256":b.sha(out)}
            elif a.out:b.once(a.out,out)
        print(b.pack(out).decode(),end="")
    except (OSError,ValueError,KeyError,OverflowError,TypeError) as e:
        ap.exit(2,"transit_triage: "+str(e)+"\n")
if __name__=="__main__":main()
