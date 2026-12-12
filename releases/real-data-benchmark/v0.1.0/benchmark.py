"""Fit tabular classifiers on local real measurements and compare held-out accuracy."""
import argparse,csv,hashlib,json,math,platform,random,statistics,sys
from collections import defaultdict
from pathlib import Path

URL="https://archive.ics.uci.edu/ml/machine-learning-databases/wine/wine.data"
DOI="https://doi.org/10.24432/C5PC7J"
DIGEST="6be6b1203f3d51df0b553a70e57b8a723cd405683958204f96d23d7cd6aea659"

def load(path):
    raw=path.read_bytes()
    if len(raw)>16*1024*1024:raise ValueError("dataset exceeds 16 MiB")
    rows={}; duplicates=0
    for i,r in enumerate(csv.reader(raw.decode("ascii").splitlines()),1):
        if len(r)!=14 or r[0] not in ("1","2","3"):raise ValueError(f"invalid row {i}")
        v=tuple(map(float,r[1:]))
        if not all(math.isfinite(z) for z in v):raise ValueError(f"non-finite input at row {i}")
        label=int(r[0])
        if v in rows:
            if rows[v]!=label:raise ValueError("conflicting labels for an identical observation")
            duplicates+=1;continue
        rows[v]=label
    if len(rows)<30:raise ValueError("too few observations")
    return rows,hashlib.sha256(raw).hexdigest(),duplicates

def split(rows,seed):
    grouped=defaultdict(list)
    for v,label in rows.items():grouped[label].append(v)
    if len(grouped)<2:raise ValueError("expected at least two classes")
    rng=random.Random(seed)
    out=[{}, {}, {}]
    for label,values in sorted(grouped.items()):
        values.sort();rng.shuffle(values)
        k=max(1,len(values)//5)
        if len(values)<5:raise ValueError("too few observations in a class")
        for d,segment in zip(out,(values[2*k:],values[:k],values[k:2*k])):
            for v in segment:d[v]=label
    return out

def feature_stats(rows):
    columns=list(zip(*rows))
    return [statistics.fmean(c) for c in columns],[statistics.pstdev(c) or 1.0 for c in columns]

def fit(rows):
    means,scales=feature_stats(rows)
    groups=defaultdict(list)
    for x,c in rows.items():groups[c].append(tuple((a-b)/s for a,b,s in zip(x,means,scales)))
    by={}
    for c,xs in sorted(groups.items()):
        cols=list(zip(*xs));by[str(c)]={"mean":[statistics.fmean(z) for z in cols],
          "var":[max(statistics.pvariance(z),1e-8) for z in cols],"prior":len(xs)/len(rows)}
    return {"schema":"stackweft.tabular-classifiers.v1","means":means,"scales":scales,"classes":by}

def predict(m,x,method):
    if method not in ("centroid","gaussian_nb"):raise ValueError("unknown classifier")
    try:
        if m["schema"]!="stackweft.tabular-classifiers.v1":raise ValueError("unsupported weights")
        means=m["means"]; scales=m["scales"]; classes=m["classes"]
        if len(x)!=13 or len(means)!=13 or len(scales)!=13 or not all(math.isfinite(v) for v in [*x,*means,*scales]) or min(scales)<=0:
            raise ValueError("invalid feature or scaling vector")
        z=[(v-b)/s for v,b,s in zip(x,means,scales)]; scores={}
        for k,p in classes.items():
            mu,var,prior=p["mean"],p["var"],p["prior"]
            if len(mu)!=13 or len(var)!=13 or not all(math.isfinite(v) for v in [*mu,*var,prior]) or min(var)<=0 or not 0<prior<=1:
                raise ValueError("invalid model parameters")
            if method=="centroid":
                scores[k]=-sum((v-b)**2 for v,b in zip(z,mu))
            else:
                scores[k]=math.log(prior)-0.5*sum(math.log(q)+(v-b)**2/q for v,b,q in zip(z,mu,var))
        if not scores or not all(math.isfinite(s) for s in scores.values()):raise ValueError("invalid model decisions")
        return int(min(scores,key=lambda k:(-scores[k],k)))
    except (KeyError,TypeError) as e:raise ValueError("invalid model format") from e

def score(model,rows,method):
    table={}
    for x,y in rows.items():
        yp=predict(model,x,method)
        row=table.setdefault(str(y),{})
        row[str(yp)]=row.get(str(yp),0)+1
    correct=sum(v.get(k,0) for k,v in table.items())
    return {"correct":correct,"total":len(rows),"accuracy":correct/len(rows),"confusion_actual_first":table}

def split_hash(rows):
    return hashlib.sha256(json.dumps(sorted(rows.items()),separators=(",",":"),allow_nan=False).encode()).hexdigest()

def evaluate(path,out,seed):
    data,digest,duplicates=load(path)
    if digest!=DIGEST:raise ValueError("dataset does not match the pinned UCI bytes")
    train,val,test=split(data,seed)
    model=fit(train)
    val_metrics={k:score(model,val,k) for k in ("centroid","gaussian_nb")}
    selected=min(val_metrics,key=lambda k:(-val_metrics[k]["correct"],k))
    final=score(model,test,selected)
    # The comparison and majority benchmark are reported without changing the chosen model.
    fixed=score(model,test,"centroid")
    majority=min(set(train.values()),key=lambda k:(-list(train.values()).count(k),k))
    majority_correct=sum(c==majority for c in test.values())
    report={"dataset_doi":DOI,"data_sha256":digest,"seed":seed,"duplicates_removed":duplicates,
            "splits":{k:{"size":len(r),"sha256":split_hash(r)} for k,r in (("train",train),("validation",val),("test",test))},
            "validation":val_metrics,"selected_on_validation":selected,"test_selected":final,
            "test_centroid":fixed,"test_majority":{"correct":majority_correct,"total":len(test)},
            "python":platform.python_version(),"selection":"highest validation correct; ties prefer lexicographically first model"}
    model["selected"]=selected
    out.mkdir()
    for n,d in (("weights.json",model),("evaluation.json",report)):
        (out/n).write_text(json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="action",required=True)
    q=s.add_parser("train");q.add_argument("data",type=Path);q.add_argument("output",type=Path);q.add_argument("--seed",type=int,default=42)
    z=s.add_parser("predict");z.add_argument("weights",type=Path);z.add_argument("features",type=float,nargs=13)
    a=p.parse_args()
    try:
        r=(evaluate(a.data,a.output,a.seed) if a.action=="train" else
           {"class":predict(m:=json.loads(a.weights.read_text(encoding="utf-8")),a.features,m.get("selected"))})
    except (OSError,ValueError,ArithmeticError,AttributeError) as e:print(f"benchmark error: {e}",file=sys.stderr);return 2
    print(json.dumps(r,sort_keys=True));return 0

if __name__=="__main__":sys.exit(main())
