"""Load complete CoilGauge weights and estimate full-load power output."""
import argparse
import json
from math import fsum, isfinite, prod
from pathlib import Path
import sys

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


def predict(weights, row, *, check_range=True):
    fields = weights["fields"]
    if not isinstance(row, dict) or set(row) != set(fields):
        raise ValueError("expected exactly AT, V, AP and RH")
    values = [row[key] for key in fields]
    if any(type(v) not in (int,float) or not isfinite(v) for v in values):
        raise ValueError("inputs must be finite numbers")
    if check_range and any(not lo <= v <= hi for v,lo,hi in zip(values,weights["lower"],weights["upper"],strict=True)):
        raise ValueError("input falls outside the published training range")
    x = [(v-m)/s for v,m,s in zip(values,weights["mean"],weights["scale"],strict=True)]
    score = weights["intercept"] + fsum(c*prod(v**p for v,p in zip(x,row,strict=True))
                    for row,c in zip(weights["powers"],weights["coefficients"],strict=True))
    if not isfinite(score):
        raise ValueError("nonfinite estimate")
    return round(score,9)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("measurement",type=Path)
    p.add_argument("--weights",type=Path, default=Path(__file__).with_name("verified-run")/"weights.json")
    a=p.parse_args()
    print(ATTR,file=sys.stderr)
    try:
        if any(t.stat().st_size > 1_000_000 for t in (a.weights,a.measurement)):
            raise ValueError("JSON input exceeds 1 MB")
        print(json.dumps({"estimated_MW":predict(json.loads(a.weights.read_text()),json.loads(a.measurement.read_text()))}))
    except (OSError,KeyError,ValueError,TypeError,ArithmeticError) as e:
        p.exit(2,f"CoilGauge: {e}\n")


if __name__ == "__main__":
    main()
