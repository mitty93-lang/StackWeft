"""HullWake: portable resistance predictions for the Delft yacht data."""
import argparse
from bisect import bisect_right
import json
import math
from pathlib import Path

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
KEYS=("buoyancy_center","prismatic","length_displacement","beam_draught","length_beam","froude")


def read(path):
    with Path(path).open("rb") as f:b=f.read(4_194_305)
    if len(b)>4_194_304:raise ValueError("Input exceeds 4 MiB.")
    return json.loads(b)


def finite(x):
    return type(x) in (float,int) and -1e6<x<1e6


def valid(m):
    if not isinstance(m,dict) or m.get("schema")!="stackweft.hullwake.v1" or m.get("features")!=list(KEYS):
        raise ValueError("Wrong model format.")
    knots=m["knots"];coef=m["coefficients"];degree=m["interaction_degree"]
    if (type(degree) is not int or not 0<=degree<=3 or len(knots)<2 or len(knots)>100 or
        any(len(k)!=2 or not all(finite(x) for x in k) for k in knots) or
        [k[0] for k in knots]!=sorted(set(k[0] for k in knots)) or
        len(coef)!=1+5*(degree+1) or not all(finite(x) for x in coef)):
        raise ValueError("Invalid fitted parameters.")
    for k in ("mean","scale","min","max"):
        if len(m[k])!=6 or not all(finite(x) for x in m[k]):raise ValueError("Invalid normalization.")
    if any(s<=0 for s in m["scale"]):raise ValueError("Invalid scale.")
    return m


def interp(points,x):
    at=max(1,min(len(points)-1,bisect_right(points,[x,float("inf")])))
    a,b=points[at-1],points[at]
    w=max(0.0,min(1.0,(x-a[0])/(b[0]-a[0])))
    return (1-w)*a[1]+w*b[1]


def design(x,mean,scale,degree):
    g=[(x[i]-mean[i])/scale[i] for i in range(6)]
    return [1.]+[g[i]*g[5]**j for j in range(degree+1) for i in range(5)]


def predict(model,row):
    if not isinstance(row,dict) or set(row)!=set(KEYS):raise ValueError("Provide the six named hull fields.")
    x=[row[k] for k in KEYS]
    if (not all(finite(v) for v in x) or not -30<=x[0]<=30 or
        not 0<x[1]<=1 or not all(0<n<=100 for n in x[2:5]) or not 0<x[5]<=2):
        raise ValueError("Nonfinite value or input outside physical input envelope.")
    xs=design(x,model["mean"],model["scale"],model["interaction_degree"])
    fit=interp(model["knots"],x[5])+sum(v*b for v,b in zip(xs,model["coefficients"]))
    inrange=all(a<=v<=b for a,v,b in zip(model["min"],x,model["max"]))
    if not -40<=fit<=40:raise ValueError("Prediction outside numerical envelope.")
    return {"resistance_ratio":round(max(math.expm1(fit),0),8),"within_training_ranges":inrange}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("input");p.add_argument("--weights",default=str(Path(__file__).parent/"verified-run/weights.json"))
    a=p.parse_args()
    try:
        d=read(a.input);m=valid(read(a.weights))
        if isinstance(d,list):
            if not 1<=len(d)<=10000:raise ValueError("Provide 1–10,000 rows.")
            output=[predict(m,r) for r in d]
        else:output=predict(m,d)
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:p.exit(2,"hullwake: "+str(e)+"\n")
    print(json.dumps(output,sort_keys=True))


if __name__=="__main__":
    main()
