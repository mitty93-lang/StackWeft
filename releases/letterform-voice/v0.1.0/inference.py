"""LetterForm inference. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse,json,math
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES=617

def read(path,limit):
    with path.open("rb") as f:
        b=f.read(limit+1)
    if len(b)>limit:raise ValueError("Input exceeds supported size")
    return json.loads(b)

def number(x):
    return type(x) in (int,float) and abs(x)<=1_000_000 and math.isfinite(x)

def vector(x):
    if not isinstance(x,list) or len(x)!=FEATURES or any(not number(v) or abs(v)>1.0001 for v in x):
        raise ValueError("Expected 617 finite ISOLET-normalized features in [-1,1]")
    return x

def weights(w):
    if (not isinstance(w,dict) or w.get("schema")!="stackweft.letterform.linear.v1" or
        w.get("labels")!=list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") or not isinstance(w.get("rows"),list) or len(w["rows"])!=26 or
        any(not isinstance(row,list) or len(row)!=FEATURES+1 or any(not number(v) for v in row) for row in w["rows"])):
        raise ValueError("Invalid LetterForm weights")
    return w

def predict(w,x):
    x=vector(x)
    logits=[math.fsum(a*b for a,b in zip(x,row))+row[-1] for row in w["rows"]]
    i=max(range(26),key=lambda i:logits[i])
    return {"letter":w["labels"][i],"logit":round(logits[i],6)}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sample",type=Path)
    p.add_argument("--weights",type=Path,default=Path(__file__).parent/"verified-run"/"weights.json")
    a=p.parse_args()
    try:print(json.dumps(predict(weights(read(a.weights,2_000_000)),read(a.sample,65536)),sort_keys=True))
    except (OSError,ValueError) as e:p.exit(2,f"letterform: {e}\n")
