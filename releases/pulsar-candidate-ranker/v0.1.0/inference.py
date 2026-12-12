"""StackWeft pulsar candidate ranking. MIT.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
from bisect import bisect_right
import argparse
import json

from pathlib import Path

CREDIT = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES = ["profile_mean","profile_std","profile_excess_kurtosis","profile_skewness",
            "dm_snr_mean","dm_snr_std","dm_snr_excess_kurtosis","dm_snr_skewness"]
SCHEMA = "stackweft.htru2.histogram-additive.v1"
SCALE = 2048


def numbers(row, n):
    if (not isinstance(row, list) or len(row) != n or any(
            type(v) not in (int,float) or not -1e6 <= v <= 1e6 for v in row)):
        raise ValueError(f"expected {n} finite numbers within ±1e6")
    return row


def validate(m):
    if (not isinstance(m,dict) or set(m)!={"schema","attribution","features","scale","edges","weights","bias","threshold"}
            or m["schema"]!=SCHEMA or m["attribution"]!=CREDIT or m["features"]!=FEATURES or m["scale"]!=SCALE):
        raise ValueError("invalid pulsar ranker metadata")
    rows, edges = m["weights"], m["edges"]
    if not isinstance(rows,list) or not isinstance(edges,list) or len(rows)!=8 or len(edges)!=8:
        raise ValueError("invalid weight or edge count")
    for cuts, row in zip(edges, rows):
        numbers(cuts,15)
        if sorted(set(cuts))!=cuts or not isinstance(row,list) or len(row)!=16:
            raise ValueError("invalid feature bins")
        if any(type(v) is not int or not -32768 <= v <= 32767 for v in row):
            raise ValueError("invalid int16 weights")
    if type(m["bias"]) is not int or not -32768 <= m["bias"] <= 32767 or type(m["threshold"]) is not int or abs(m["threshold"])>300000:
        raise ValueError("invalid intercept or threshold")
    return m


def unique(pairs):
    result={}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def read(path):
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as f:
        raw=f.read(65537)
    if len(raw)>65536:
        raise ValueError("JSON input exceeds 64 KiB")
    return json.loads(raw,object_pairs_hook=unique)


def integer_score(m, features):
    return m["bias"] + sum(row[bisect_right(cuts,v)] for v,cuts,row in zip(features,m["edges"],m["weights"]))


def infer(m, row):
    numbers(row,8)
    score=integer_score(m,row)
    return {"rank_score":score,"candidate":int(score>=m["threshold"]),"attribution":CREDIT}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights",type=Path)
    p.add_argument("features",type=Path)
    args=p.parse_args()
    try:
        print(json.dumps(infer(validate(read(args.weights)),read(args.features)),indent=2))
    except (ValueError,OSError,RecursionError) as exc:
        p.exit(2,f"{exc}\n")
