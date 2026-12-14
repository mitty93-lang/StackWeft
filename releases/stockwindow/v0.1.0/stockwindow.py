"""Forecast four-week demand and review a proposed stock buffer offline."""
# SPDX-License-Identifier: MIT
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

SHA="dededa20f199af8f2bb96184bb1696befda902849a700bde283fe763afc90ba9"
ORIGINS=(40,44,48)


def load(path):
    with path.open("rb") as f:
        raw=f.read(2_000_001)
    if hashlib.sha256(raw).hexdigest()!=SHA:
        raise ValueError("dataset SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        raw=z.read("Sales_Transactions_Dataset_Weekly.csv")
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if len(rows)!=811 or len({r["Product_Code"] for r in rows})!=811:
        raise ValueError("unexpected product count")
    return [[int(r["W"+str(i)]) for i in range(52)] for r in rows]


def basis(x):
    if len(x)!=12 or any(type(v) is not int or v<0 or v>1_000_000 for v in x):
        raise ValueError("supply exactly twelve nonnegative unit sales counts")
    return [1, sum(x[-4:]),sum(x[-8:-4]),sum(x[:4]),x[-1],sum(v==0 for v in x)]


def forecast(m,x):
    return max(0,sum(a*b for a,b in zip(m["weights"],basis(x),strict=True)))


def review(m,x,stock,arriving,buffer):
    if any(type(v) is not int or not 0<=v<=1_000_000 for v in (stock,arriving,buffer)):
        raise ValueError("invalid stock, arrivals, or buffer")
    f=forecast(m,x)
    return {"forecast_units_four_weeks":round(f,6),"review_quantity":max(0,math.ceil(f)+buffer-stock-arriving),
            "buffer_units":buffer,"orders_placed":0}


def train(source,out):
    import numpy as np
    rows=load(source)
    pairs=[(basis(x[t-12:t]),sum(x[t:t+4])) for x in rows for t in range(12,36,4)]
    matrix,y=map(np.array,zip(*pairs))
    # Standardized ridge form, exported directly to raw features.
    scaled=matrix.astype(float)
    mean=scaled.mean(0); mean[0]=0
    scale=scaled.std(0); scale[scale==0]=1
    scaled=(scaled-mean)/scale
    reg=np.eye(scaled.shape[1])*20; reg[0,0]=0
    normalized=np.linalg.solve(scaled.T@scaled+reg,scaled.T@y)
    weights=normalized/scale
    weights[0]-=mean@weights
    m={"schema":1,"weights":weights.tolist()}
    errors={"ridge":[],"previous_four_weeks":[],"zero":[]}
    for x in rows:
        for t in ORIGINS:
            y=sum(x[t:t+4])
            for k,p in (("ridge",forecast(m,x[t-12:t])),("previous_four_weeks",sum(x[t-4:t])),("zero",0)):
                errors[k].append(abs(y-p))
    ev={"data_sha256":SHA,"products":len(rows),"training_windows":len(pairs),
        "holdout":{"origins":list(ORIGINS),"windows":len(errors["ridge"]),
                   "mae":{k:round(sum(v)/len(v),6) for k,v in errors.items()}},"numpy":np.__version__}
    out.mkdir(exist_ok=True)
    for n,d in (("weights",m),("evaluation",ev),("example",{"recent":rows[0][28:40],"stock":20,"arriving":3,"buffer":5})):
        (out/f"{n}.json").write_text(json.dumps(d,sort_keys=True,separators=(",",":"))+"\n")
    print(json.dumps(ev,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(required=True,dest="op")
    a=sub.add_parser("train");a.add_argument("source",type=Path);a.add_argument("output",type=Path)
    b=sub.add_parser("review");b.add_argument("weights",type=Path);b.add_argument("input",type=Path)
    args=p.parse_args()
    try:
        if args.op=="train": train(args.source,args.output)
        else:
            m=json.loads(args.weights.read_text()); d=json.loads(args.input.read_text())
            out=review(m,d["recent"],d["stock"],d["arriving"],d["buffer"])
            print(json.dumps(out,sort_keys=True))
    except (OSError,ValueError,KeyError,TypeError) as exc:
        p.exit(2,f"StockWindow rejected input: {exc}\n")
