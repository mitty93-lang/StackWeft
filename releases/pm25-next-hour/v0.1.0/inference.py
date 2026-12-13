"""StormSill PM2.5 inference. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import json
import math
from pathlib import Path

KEYS = ("pm_now", "pm_1h_ago", "pm_2h_ago", "pm_3h_ago", "pm_6h_ago",
        "pm_24h_ago", "temperature", "pressure", "dew_point", "rain", "wind_speed", "hour")
SPEC = "stackweft.stormsill.hgb.v1"


def features(row):
    if not isinstance(row, dict) or set(row) != set(KEYS):
        raise ValueError("Use exactly these fields: " + ", ".join(KEYS))
    vals = []
    for key in KEYS:
        value = row[key]
        if value is None and key not in ("pm_now", "hour"):
            vals.append(None)
            continue
        if type(value) not in (int, float) or abs(value) > 10**7 or not math.isfinite(value):
            raise ValueError(f"Invalid {key}")
        if (key.startswith("pm_") or key in ("rain", "wind_speed")) and value < 0:
            raise ValueError(f"Negative {key}")
        if key == "hour" and (int(value) != value or not 0 <= value < 24):
            raise ValueError("hour must be an integer from 0 to 23")
        vals.append(value)
    for lag in (1, 2, 3, 4, 5):
        vals.append(None if vals[lag] is None else vals[0] - vals[lag])
    return vals


def load_weights(path):
    raw = path.read_bytes()
    if len(raw) > 4_000_000:
        raise ValueError("Weights exceed maximum size")
    w = json.loads(raw)
    def finite(x):
        return type(x) in (int, float) and abs(x) <= 10**7 and math.isfinite(x)
    if (not isinstance(w, dict) or w.get("schema") != SPEC or w.get("keys") != list(KEYS)
            or not finite(w.get("base")) or not isinstance(w.get("trees"), list)
            or not 1 <= len(w["trees"]) <= 400):
        raise ValueError("Unsupported weight format")
    for tree in w["trees"]:
        if not isinstance(tree, list) or not 1 <= len(tree) <= 127:
            raise ValueError("Invalid tree size")
        for j, node in enumerate(tree):
            if not isinstance(node, list) or len(node) not in (1, 5):
                raise ValueError("Invalid tree node")
            if len(node) == 1:
                if not finite(node[0]):
                    raise ValueError("Invalid leaf value")
            else:
                i, threshold, missing_left, lch, rch = node
                if (type(i) is not int or not 0 <= i < len(KEYS)+5 or not (threshold is None or finite(threshold))
                        or type(missing_left) is not bool or any(type(c) is not int or not j < c < len(tree) for c in (lch,rch))):
                    raise ValueError("Invalid branch")
    return w


def score(w, row):
    vals = features(row)
    total = w["base"]
    for tree in w["trees"]:
        i = 0
        while len(tree[i]) != 1:
            f, cut, missing_left, left, right = tree[i]
            value = vals[f]
            i = left if (missing_left if value is None else (cut is None or value <= cut)) else right
        total += tree[i][0]
    return {"pm25_next_hour_ug_m3":round(max(0,total), 8),
            "persistence_ug_m3":vals[0]}


def main():
    p = argparse.ArgumentParser(description="Offline one-hour PM2.5 forecast")
    p.add_argument("measurement", type=Path)
    p.add_argument("--weights", type=Path, default=Path(__file__).parent/"verified-run"/"weights.json")
    a = p.parse_args()
    try:
        if a.measurement.stat().st_size > 16_384:
            raise ValueError("Measurement exceeds 16 KiB")
        result = score(load_weights(a.weights), json.loads(a.measurement.read_bytes()))
        print(json.dumps(result, sort_keys=True, allow_nan=False))
    except (OSError, ValueError, TypeError) as exc:
        p.exit(2, f"stormsill: {exc}\n")

if __name__ == "__main__":
    main()
