# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""MailSift portable inference on UCI Spambase's ordered feature vector."""
import argparse
import json
import math
from pathlib import Path

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ROOT = Path(__file__).resolve().parent

def log_features(values):
    if (not isinstance(values, list) or len(values) != 57 or
        any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in values)
        or any(v > 100 for v in values[:54])):
        raise ValueError("expected 54 percentages followed by three finite nonnegative run-length values")
    return [math.log1p(x) for x in values]

def load(path=ROOT / "verified-run/weights.json"):
    w = json.loads(path.read_text(encoding="utf-8"))
    if w.get("schema") != 1 or w.get("transform") != "log1p":
        raise ValueError("unrecognized model format")
    for key in ("center", "scale", "coefficients"):
        if len(w[key]) != 57 or not all(math.isfinite(x) for x in w[key]):
            raise ValueError("invalid model vector")
    if min(w["scale"]) <= 0 or not math.isfinite(w["intercept"]):
        raise ValueError("invalid model parameters")
    if not 0 < w["threshold"] < 1:
        raise ValueError("invalid threshold")
    return w

def classify(features, weights):
    vector = log_features(features)
    score = weights["intercept"] + math.fsum(
        c*(x-m)/s for x,c,m,s in zip(vector, weights["coefficients"], weights["center"], weights["scale"]))
    prob = (1 / (1 + math.exp(-score))) if score >= 0 else math.exp(score)/(1+math.exp(score))
    return {"spam_score":prob, "review_as_spam":prob >= weights["threshold"]}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("features", type=Path)
    p.add_argument("--weights", type=Path, default=ROOT / "verified-run/weights.json")
    a = p.parse_args()
    try:
        with a.features.open("rb") as f:
            raw = f.read(32769)
        if len(raw) > 32768:
            raise ValueError("feature JSON exceeds 32 KiB")
        prediction = classify(json.loads(raw), load(a.weights))
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as e:
        p.exit(2, f"{ATTR}\nMailSift: invalid input: {e}\n")
    print(json.dumps(prediction))

if __name__ == "__main__":
    main()
