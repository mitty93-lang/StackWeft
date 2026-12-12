# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Check split hashes, separation and replay accuracy without NumPy."""
import hashlib
import json
import math
import statistics
from pathlib import Path
from inference import CREDIT, DATA_SHA256, load, predict

ROOT=Path(__file__).resolve().parent/"verified-run"


def verify(path=ROOT):
    report=json.loads((path/"evaluation.json").read_text(encoding="utf-8"))
    if report["attribution"]!=CREDIT or report["dataset_sha256"]!=DATA_SHA256:
        raise ValueError("source identity changed")
    weight=path/"weights.json"
    if hashlib.sha256(weight.read_bytes()).hexdigest()!=report["weights_sha256"]:
        raise ValueError("weight hash changed")
    model=load(weight)
    ids=set()
    seen=0
    results={}
    for name,low,high in (("train",70,78),("validation",79,80),("test",81,82)):
        raw=(path/(name+".json")).read_bytes()
        rows=json.loads(raw)
        expected=report["splits"][name]
        if not len(rows)==expected["records"] or hashlib.sha256(raw).hexdigest()!=expected["sha256"]:
            raise ValueError("split content changed")
        errors=[]
        for features,mpg in rows:
            key=tuple(features)
            if key in ids or not low<=features[5]<=high:
                raise ValueError("split overlap or incorrect model year")
            ids.add(key)
            if not math.isfinite(mpg) or mpg<=0:
                raise ValueError("invalid fuel consumption label")
            errors.append(abs(predict(model,features)-mpg))
        seen+=len(rows)
        observed={"records":len(rows),"mae_mpg":round(statistics.fmean(errors),6),
                  "rmse_mpg":round(math.sqrt(statistics.fmean(e*e for e in errors)),6)}
        if observed!=report["scores"][name]:
            raise ValueError("replayed metrics differ")
        results[name]=observed
    if seen+report["dropped_missing_or_duplicate"]!=report["source_rows"]:
        raise ValueError("row accounting differs")
    return results


if __name__=="__main__":
    print(json.dumps(verify(),indent=2))
