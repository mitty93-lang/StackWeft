"""DriveSignature: portable classification from already extracted UCI drive features."""
import argparse,json,math
from pathlib import Path

DIM=48
LABELS=list(range(1,12))
ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


def vector(x):
    if (not isinstance(x,list) or len(x)!=DIM or
            any(type(v) not in (int,float) or not -1e12<=v<=1e12 for v in x)):
        raise ValueError("expected 48 finite ordered features")
    return x


def validate(w):
    if (not isinstance(w,dict) or set(w)!={"schema","attribution","labels","mean","scale","coef","intercepts"}
            or w["schema"]!="stackweft.drive-logistic.v1" or w["attribution"]!=ATTR
            or w["labels"]!=LABELS):
        raise ValueError("invalid model metadata")
    vector(w["mean"]); vector(w["scale"])
    if min(w["scale"])<1e-12:
        raise ValueError("invalid scale")
    c,b=w["coef"],w["intercepts"]
    if (not isinstance(c,list) or len(c)!=len(LABELS) or not isinstance(b,list)
            or len(b)!=len(LABELS) or any(type(v) not in (int,float) or not -1e12<=v<=1e12 for v in b)):
        raise ValueError("invalid coefficient dimensions")
    for xs in c:
        vector(xs)
    return w


def predict(w,x):
    v=[(z-m)/s for z,m,s in zip(vector(x),w["mean"],w["scale"])]
    logits=[math.fsum(u*t for u,t in zip(v,p))+b for p,b in zip(w["coef"],w["intercepts"])]
    best=max(range(len(logits)),key=logits.__getitem__)
    return {"condition_id":w["labels"][best],"logit":round(logits[best],8)}


def read(path):
    with Path(path).open("rb") as f:
        raw=f.read(2_000_001)
    if len(raw)>2_000_000:
        raise ValueError("JSON input exceeds 2 MB")
    return json.loads(raw)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("features")
    p.add_argument("--weights",default=Path(__file__).parent/"verified-run/weights.json")
    a=p.parse_args()
    try:
        w=validate(read(a.weights));x=read(a.features)
        if isinstance(x,list) and x and isinstance(x[0],list):
            if len(x)>1024:raise ValueError("batch exceeds 1024 observations")
            result=[predict(w,row) for row in x]
        else:
            result=predict(w,x)
        print(json.dumps(result,indent=2,allow_nan=False))
    except (ValueError,OSError,OverflowError,RecursionError) as e:
        p.exit(2,"DriveSignature: "+str(e)+"\n")


if __name__=="__main__":
    main()
