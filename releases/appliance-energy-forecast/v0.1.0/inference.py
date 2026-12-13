"""StackWeft: Appliance Energy Forecast.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import struct
import sys

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
FEATURES = ["lag_30m_wh", "lag_20m_wh", "lag_10m_wh", "lag_0m_wh", "minute_of_day", "day_of_week"]


def read(path):
    with Path(path).open("rb") as f:
        raw = f.read(1_000_001)
    if len(raw) > 1_000_000:
        raise ValueError("JSON file exceeds size limit")
    return json.loads(raw)


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def features(row):
    if type(row) is not dict or set(row) != {"observed_at", "recent_wh"} or type(row["recent_wh"]) is not list or len(row["recent_wh"]) != 4:
        raise ValueError("supply observed_at and four chronological recent_wh readings")
    dt = datetime.strptime(row["observed_at"], "%Y-%m-%d %H:%M:%S")
    if dt.strftime("%Y-%m-%d %H:%M:%S") != row["observed_at"] or dt.minute % 10 or dt.second:
        raise ValueError("observed_at must be on the ten-minute grid")
    if any(type(v) not in (int, float) or not 0 <= v <= 10000 for v in row["recent_wh"]):
        raise ValueError("invalid meter reading")
    return [f32(v) for v in row["recent_wh"]] + [dt.hour * 60 + dt.minute, dt.weekday()]


def validate(model):
    if model.get("features") != FEATURES or model.get("format") != "stackweft.energy.forest.v1":
        raise ValueError("unexpected model format or feature order")
    if type(model.get("base_centiwh")) is not int or not 0 <= model["base_centiwh"] <= 1_000_000:
        raise ValueError("invalid base value")
    trees = model.get("trees")
    if type(trees) is not list or not 1 <= len(trees) <= 64:
        raise ValueError("invalid number of trees")
    for tree in trees:
        if type(tree) is not list or not 1 <= len(tree) <= 63:
            raise ValueError("invalid tree length")
        owned = []
        for i, node in enumerate(tree):
            if type(node) is not list:
                raise ValueError("invalid node")
            if len(node) == 1 and type(node[0]) is int and abs(node[0]) <= 1_000_000:
                continue
            if len(node) != 4:
                raise ValueError("invalid branch")
            feat, split, left, right = node
            if (type(feat) is not int or not 0 <= feat < len(FEATURES) or type(split) not in (float, int)
                or not -10000 <= split <= 10000 or any(type(c) is not int or not i < c < len(tree) for c in (left, right))):
                raise ValueError("invalid tree structure")
            owned.extend((left, right))
        if sorted(owned) != list(range(1, len(tree))):
            raise ValueError("invalid branch ownership")
    return model


def estimate(model, vector):
    score = model["base_centiwh"]
    for tree in model["trees"]:
        i = 0
        while len(tree[i]) == 4:
            f, threshold, left, right = tree[i]
            i = left if vector[f] <= threshold else right
        score += tree[i][0]
    return max(0, score) / 100


def main():
    print(ATTR, file=sys.stderr)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("weights", type=Path)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        answer = estimate(validate(read(args.weights)), features(read(args.input)))
    except (OSError, ValueError, TypeError, OverflowError, AttributeError, RecursionError) as exc:
        p.exit(2, f"{exc}\n")
    print(json.dumps({"forecast_wh": answer, "horizon_minutes": 10}))


if __name__ == "__main__":
    main()
