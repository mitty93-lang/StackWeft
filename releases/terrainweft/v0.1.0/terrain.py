"""TerrainWeft: offline Landsat Statlog batch inference and evidence reports."""
import argparse
from collections import Counter
import hashlib
import gzip
import json
from pathlib import Path

LABELS={1:"red soil",2:"cotton crop",3:"grey soil",4:"damp grey soil",5:"soil with vegetation stubble",7:"very damp grey soil"}
WIDTH=36
MAX_ROWS=500_000
PIN={"sat.trn":"e896dc88a960fa2404160fc4c3cb3dc53fcf4afd80ba920bf2d261bd42d12613",
     "sat.tst":"4b9167b8a92baafafed7c8809aef86d0683a5e685c19d98d119fa6974f0f2479"}
ROOT=Path(__file__).resolve().parent

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def dataset_digest(path):
    output=hashlib.sha256()
    read=0
    with gzip.open(path,"rb") as src:
        for chunk in iter(lambda:src.read(32768),b""):
            read+=len(chunk)
            if read>1_000_000:
                fail("dataset expansion exceeded bounds")
            output.update(chunk)
    return output.hexdigest()

def rows(path,labeled):
    with (gzip.open(path,"rb") if path.suffix==".gz" else path.open("rb")) as source:
        line=0
        while raw:=source.readline(257):
            line+=1
            if len(raw)>256 or line>MAX_ROWS:
                raise ValueError(f"line {line}: input exceeds row limit")
            fields=raw.split()
            if len(fields)!=WIDTH+int(labeled) or any(not s.isdigit() or len(s)>3 for s in fields):
                raise ValueError(f"line {line}: expected {WIDTH} unsigned integer band values"+(" and one reference label" if labeled else ""))
            values=tuple(map(int,fields))
            x=values[:WIDTH]
            y=values[-1] if labeled else None
            if max(x)>255 or labeled and y not in LABELS:
                raise ValueError(f"line {line}: value outside uint8 or reference class invalid")
            yield x,y
        if not line:
            raise ValueError("input is empty")

def load(path):
    with path.open("rb") as file:
        raw=file.read(5_000_001)
    return checked_weights(json.loads(raw)) if len(raw)<=5_000_000 else fail("oversize weights")

def fail(message):
    raise ValueError(message)

def checked_weights(model):
    if not isinstance(model,dict) or model.get("schema")!="terrainweft.forest.v1" or model.get("classes")!=list(LABELS):
        fail("wrong weights schema or class order")
    forest=model.get("forest")
    if not isinstance(forest,list) or not 1<=len(forest)<=128:
        fail("invalid forest count")
    for tree in forest:
        if not isinstance(tree,list) or not 1<=len(tree)<=8191:
            fail("invalid tree size")
        edges=[0]*len(tree)
        for i,node in enumerate(tree):
            if not isinstance(node,list) or any(type(v) is not int for v in node):
                fail("invalid node")
            if len(node)==1 and node[0] in LABELS:
                continue
            if len(node)!=4:
                fail("invalid split")
            feature,cut,left,right=node
            if not (0<=feature<WIDTH and 0<=cut<=254 and i<left<right<len(tree)):
                fail("invalid tree topology or threshold")
            edges[left]+=1
            edges[right]+=1
        if any(count!=1 for count in edges[1:]):
            fail("tree contains shared/unreachable nodes")
    return forest

def vote(forest,x):
    scores=dict.fromkeys(LABELS,0)
    for tree in forest:
        ix=0
        while len(node:=tree[ix])==4:
            feature,cut,left,right=node
            ix=left if x[feature]<=cut else right
        scores[node[0]]+=1
    ranked=sorted(scores,key=lambda k:(-scores[k],k))
    return ranked[0],scores[ranked[0]],scores[ranked[0]]-scores[ranked[1]]

def score(confusion):
    total=sum(sum(row.values()) for row in confusion.values())
    correct=sum(confusion[k][k] for k in LABELS)
    f1=[]
    for k in LABELS:
        den=sum(confusion[k].values())+sum(row[k] for row in confusion.values())
        f1.append(2*confusion[k][k]/den if den else 0)
    return {"records":total,"correct":correct,"accuracy":round(correct/total,8),
            "macro_f1_all_six_classes":round(sum(f1)/len(f1),8),
            "confusion_rows_actual_columns_predicted":confusion}

def report(forest,records,min_margin,sink=None):
    totals=Counter()
    extents=[[255,0] for _ in range(WIDTH)]
    confusion={k:dict.fromkeys(LABELS,0) for k in LABELS}
    reviewed=0
    for number,(x,y) in enumerate(records,1):
        label,agree,margin=vote(forest,x)
        totals[label]+=1
        review=margin<min_margin
        reviewed+=review
        for i,pixel in enumerate(x):
            extents[i][0]=min(extents[i][0],pixel)
            extents[i][1]=max(extents[i][1],pixel)
        if y is not None:
            confusion[y][label]+=1
        if sink is not None:
            sink.write(f"{number},{label},{LABELS[label]},{agree},{margin},{str(review).lower()}\n")
    result={"records":number,"predicted_counts":dict(sorted(totals.items())),
            "feature_min_max_row_major":extents,"trees":len(forest),
            "review_below_vote_margin":min_margin,"review_rows":reviewed}
    if y is not None:
        result["metrics"]=score(confusion)
    return result

def main():
    import os
    import tempfile
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input",type=Path)
    p.add_argument("--labeled",action="store_true")
    p.add_argument("--weights",type=Path,default=ROOT/"verified-run/weights.json")
    p.add_argument("--predictions",type=Path,help="New output CSV; never overwrite")
    p.add_argument("--min-margin",type=int,default=3,help="Vote margin threshold for review")
    a=p.parse_args()
    try:
        forest=load(a.weights)
        if not 0<=a.min_margin<=len(forest)+1:
            fail("min-margin outside tree-count bounds")
        records=rows(a.input,a.labeled)
        if a.predictions:
            with tempfile.TemporaryDirectory(dir=a.predictions.parent) as temp:
                stage=Path(temp)/"predictions.csv"
                with stage.open("w",encoding="utf-8",newline="") as sink:
                    sink.write("row,class_id,class_name,agreeing_trees,vote_margin,review\n")
                    result=report(forest,records,a.min_margin,sink)
                os.link(stage,a.predictions)
        else:
            result=report(forest,records,a.min_margin)
    except (OSError,ValueError,RecursionError) as exc:
        p.exit(2,f"terrainweft: {exc}\n")
    print(json.dumps(result,sort_keys=True))
    return 0

if __name__=="__main__":
    raise SystemExit(main())
