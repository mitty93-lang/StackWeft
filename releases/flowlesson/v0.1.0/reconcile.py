"""Use the independent USGS JSON carrier to corroborate RDB study observations."""
import argparse
import hashlib
import json
from datetime import date
from pathlib import Path
from flowlesson import source,examples,window_digest
PINS=("29c5c831542055f91d2f22ab8d9c1b1c9d2f57a4a6e6db5279d83f955898e20b",
      "393ae9abf8aba75e79d337546d7af9fdae3c30b69785cb3ff19e85541970205f")
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rdb",type=Path);p.add_argument("waterml_json",type=Path);a=p.parse_args()
    raw,json_bytes=(x.read_bytes() for x in (a.rdb,a.waterml_json))
    if tuple(hashlib.sha256(d).hexdigest() for d in (raw,json_bytes))!=PINS:
        raise ValueError("source byte pins differ")
    acquired=json.loads(json_bytes)["value"]["timeSeries"]
    if len(acquired)!=1:raise ValueError("not one series")
    t=acquired[0]
    if t["sourceInfo"]["siteCode"][0]["value"]!="01646500" or t["variable"]["variableCode"][0]["value"]!="00060":
        raise ValueError("wrong site or series")
    rows={}
    for group in t["values"]:
        for x in group["value"]:
            if x["qualifiers"]==["A"] and x["value"]:
                day=date.fromisoformat(x["dateTime"][:10]); val=float(x["value"])
                if day in rows or not 0<val<=2e6:raise ValueError("invalid JSON record")
                rows[day]=val
    if rows!=source(raw): raise ValueError("USGS carrier mismatch")
    g=examples(rows)
    print(json.dumps({"matched_genuine_approved_daily_rows":len(rows),"train_validation_test_counts":[len(z) for z in g],
                       "split_target_digests":[window_digest(z) for z in g]},sort_keys=True,indent=2))
    return 0
if __name__=="__main__": main()
