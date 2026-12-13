"""Train CoilGauge using the UCI Combined Cycle Power Plant measurements."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import numpy as np
import pandas as pd
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from sklearn.linear_model import LinearRegression, Ridge

FIELDS = ["AT", "V", "AP", "RH"]
DATA_SHA = "3c1fc11025f8424f8d95802d8b7086dffd3f73a552c6dcab3d973620986194b2"


def fold(row):
    return int.from_bytes(hashlib.sha256("|".join(f"{x:.2f}" for x in row).encode()).digest()[:8], "big") % 10


def metrics(real, prediction):
    e = real - prediction
    return {"mae_MW": round(float(np.mean(np.abs(e))), 9), "rmse_MW": round(float(np.sqrt(np.mean(e**2))), 9)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("data", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    if hashlib.sha256(a.data.read_bytes()).hexdigest() != DATA_SHA:
        p.error("source data checksum mismatch")
    df = pd.read_csv(a.data)
    x, y = df[FIELDS].to_numpy(float), df.PE.to_numpy(float)
    f = np.array([fold(r) for r in x])
    train, validate, test = f < 6, (f >= 6) & (f < 8), f >= 8
    val = {"linear": metrics(y[validate], LinearRegression().fit(x[train],y[train]).predict(x[validate]))}
    options = []
    for degree in (2, 3, 4, 5):
        for alpha in (0.05, 1.0):
            scale = StandardScaler().fit(x[train])
            poly = PolynomialFeatures(degree=degree,include_bias=False).fit(scale.transform(x[train]))
            trainx = poly.transform(scale.transform(x[train]))
            model = Ridge(alpha=alpha).fit(trainx,y[train])
            name = f"ridge_d{degree}_a{alpha:g}"
            val[name] = metrics(y[validate],model.predict(poly.transform(scale.transform(x[validate]))))
            options.append((val[name]["mae_MW"], degree, alpha))
    _, degree, alpha = min(options)
    fit = train | validate
    scaler = StandardScaler().fit(x[fit])
    poly = PolynomialFeatures(degree=degree,include_bias=False).fit(scaler.transform(x[fit]))
    reg = Ridge(alpha=alpha).fit(poly.transform(scaler.transform(x[fit])),y[fit])
    round_vec = lambda z: [round(float(v),12) for v in z]
    weights = dict(fields=FIELDS, mean=round_vec(scaler.mean_), scale=round_vec(scaler.scale_),
                   lower=round_vec(x[fit].min(axis=0)),upper=round_vec(x[fit].max(axis=0)),
                   powers=poly.powers_.tolist(), coefficients=round_vec(reg.coef_), intercept=round(float(reg.intercept_),12),
                   degree=degree, alpha=alpha)
    from inference import predict
    result = [predict(weights,dict(zip(FIELDS,map(float,r))),check_range=False) for r in x[test]]
    baseline = LinearRegression().fit(x[fit],y[fit])
    baseline_estimates=baseline.predict(x[test])
    scores = dict(dataset_sha256=DATA_SHA, train_rows=int(train.sum()), validation_rows=int(validate.sum()),
                  test_rows=int(test.sum()), validation=val, test=metrics(y[test],result),
                  linear_test=metrics(y[test],baseline_estimates),
                  outside_training_range=int(((x[test]<x[fit].min(axis=0)) | (x[test]>x[fit].max(axis=0))).any(axis=1).sum()),
                  packed_json_bytes=len(json.dumps(weights,separators=(",",":"),sort_keys=True).encode()))
    ix = next(i for i,r in enumerate(x[test]) if np.all(r>=weights["lower"]) and np.all(r<=weights["upper"]))
    record=dict(input=dict(zip(FIELDS, map(float,x[test][ix]))),prediction=result[ix], measured_MW=float(y[test][ix]))
    a.output.mkdir(parents=True, exist_ok=True)
    for name,value in (("evaluation",scores),("weights",weights),("example",record["input"]),("example-result",record)):
        (a.output/(name+".json")).write_text(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n")
    with (a.output/"paired-holdout.csv").open("w", newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["case_id","segment","observed","baseline","candidate"])
        for ix,row,actual,b,c in zip(np.flatnonzero(test),x[test],y[test],baseline_estimates,result):
            band="under-15C" if row[0] < 15 else "15-to-25C" if row[0] < 25 else "25C-and-up"
            writer.writerow([f"uci-csv-row-{ix+2}",band,f"{actual:.2f}",f"{b:.9f}",f"{c:.9f}"])
    print(json.dumps(scores,indent=2))


if __name__ == "__main__":
    main()
