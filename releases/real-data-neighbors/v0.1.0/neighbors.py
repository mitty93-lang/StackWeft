"""Train a nearest-neighbor classifier and compare it to an immutable baseline."""
import argparse,hashlib,json,math,platform,sys
from collections import Counter
from pathlib import Path
from benchmark import DIGEST,load,split,feature_stats,split_hash

def encode(a,mean,scale):
    if len(a)!=13 or len(mean)!=13 or len(scale)!=13 or not all(math.isfinite(v) for v in [*a,*mean,*scale]) or min(scale)<=0:
        raise ValueError("expected 13 finite features and valid scales")
    z=[(v-m)/s for v,m,s in zip(a,mean,scale)]
    if not all(math.isfinite(v) for v in z):raise ValueError("non-finite transformed feature")
    return z

def fit(rows):
    mean,scale=feature_stats(rows)
    return {"schema":"stackweft.neighbors.v1","means":mean,"scales":scale,
            "vectors":[{"label":y,"x":encode(x,mean,scale)} for x,y in sorted(rows.items())]}

def predict(m,raw,k=None):
    try:
        if m["schema"]!="stackweft.neighbors.v1":raise ValueError("unsupported model schema")
        if k is None:k=m["k"]
        if type(k) is not int or k<1 or k>len(m["vectors"]):raise ValueError("invalid neighbor count")
        x=encode(raw,m["means"],m["scales"]);ranks=[]
        for i,row in enumerate(m["vectors"]):
            y=row["x"];label=row["label"]
            if len(y)!=13 or not all(math.isfinite(v) for v in y) or type(label) is not int:
                raise ValueError("invalid stored vector")
            dist=sum((a-b)**2 for a,b in zip(x,y))
            if not math.isfinite(dist):raise ValueError("non-finite distance")
            ranks.append((dist,i,label))
        nearest=sorted(ranks)[:k];counts=Counter(a[2] for a in nearest)
        return min(counts,key=lambda label:(-counts[label],sum(a[0] for a in nearest if a[2]==label),label))
    except (KeyError,TypeError,OverflowError) as e:raise ValueError("invalid neighbor model") from e

def metric(m,rows,k):
    correct=sum(predict(m,x,k)==y for x,y in rows.items())
    return {"correct":correct,"total":len(rows),"accuracy":correct/len(rows)}

def train(data_path,baseline_path,out):
    data,ds_sha,duplicates=load(data_path)
    baseline_bytes=baseline_path.read_bytes()
    prior=json.loads(baseline_bytes)
    if ds_sha!=DIGEST or not isinstance(prior,dict) or prior.get("data_sha256")!=ds_sha or prior.get("seed")!=42:
        raise ValueError("baseline provenance does not match pinned data and seed")
    tr,va,te=split(data,42)
    splits={k:{"size":len(r),"sha256":split_hash(r)} for k,r in (("train",tr),("validation",va),("test",te))}
    if prior.get("splits")!=splits:raise ValueError("baseline splits do not match")
    b=prior.get("test_selected",{});n=b.get("correct")
    if type(n) is not int or not 0<=n<=len(te) or b.get("total")!=len(te):raise ValueError("invalid baseline metric")
    model=fit(tr);v={k:metric(model,va,k) for k in (1,3,5,7)}
    k=min(v,key=lambda k:(-v[k]["correct"],k));model["k"]=k
    final=metric(model,te,k)
    report={"dataset_sha256":ds_sha,"dataset_doi":"https://doi.org/10.24432/C5PC7J","seed":42,
            "duplicates_removed":duplicates,"splits":splits,"model":"standardized Euclidean k-nearest neighbors",
            "validation_scores":v,"k_selected":k,"baseline_name":prior["selected_on_validation"],
            "baseline_receipt_sha256":hashlib.sha256(baseline_bytes).hexdigest(),"baseline_test_correct":n,
            "test":final,"difference_in_correct":final["correct"]-n,"runtime":platform.python_version()}
    out.mkdir()
    for f,d in (("weights.json",model),("evaluation.json",report)):
        (out/f).write_text(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="action",required=True)
    q=s.add_parser("train");q.add_argument("data",type=Path);q.add_argument("baseline",type=Path);q.add_argument("output",type=Path)
    q=s.add_parser("predict");q.add_argument("weights",type=Path);q.add_argument("features",nargs=13,type=float)
    a=p.parse_args()
    try:r=train(a.data,a.baseline,a.output) if a.action=="train" else {"class":predict(json.loads(a.weights.read_text()),a.features)}
    except (OSError,ValueError,KeyError,AttributeError,ArithmeticError) as e:print(f"model error: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True));return 0
if __name__=="__main__":sys.exit(main())
