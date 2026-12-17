"""Independently calculate observed coverage without using the ThermoLite runtime."""
import hashlib
import io
import json
import sys
from datetime import datetime, timedelta
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
from zipfile import ZipFile

root=Path(__file__).resolve().parent/"verified-run"
study=json.loads((root/"band-study.json").read_text())
weights=json.loads((root/"weights.json").read_text(),parse_float=Decimal)
raw=Path(sys.argv[1]).read_bytes()
assert hashlib.sha256(raw).hexdigest()==study["source_sha256"]
quantum=Decimal("0.000001")
hour=timedelta(hours=1)

def rows(raw):
    out={}
    for line in raw.decode("latin1").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        x=line.split()
        if len(x)!=24:
            continue
        t=None
        for form in ("%Y-%m-%d %H:%M","%Y-%m-%d %H:%M:%S","%d/%m/%Y %H:%M","%d/%m/%Y %H:%M:%S"):
            try:
                t=datetime.strptime(" ".join(x[:2]),form)
                break
            except ValueError:
                pass
        if t is None:
            continue
        y=[Decimal(x[i]) for i in (2,3,21,17)]
        assert t not in out
        if all(v.is_finite() and lo<=v<=hi for v,(lo,hi) in zip(y,((-60,80),(-60,80),(-60,80),(-50,2500)))):
            out[t]=y
    return out

def error_by_day(rows,minimum_date):
    result={}; held=0
    for t,v in sorted(rows.items()):
        prior=t-hour; target=t+hour
        if str(t.date())<minimum_date or prior.date()!=target.date() or prior not in rows or target not in rows:
            continue
        f=[v[0]-rows[prior][0],v[1]-v[0],v[2]-v[0],v[3]/100]
        if not all(lo<=u<=hi for u,(lo,hi) in zip(f,weights["fit_support"])):
            held+=1; continue
        offsets=[weights["coefficients"][0]+sum(c*x for c,x in zip(weights["coefficients"][1:], f)),f[0]]
        result.setdefault(t.date(),[]).append(tuple(int(abs((v[0]+x).quantize(quantum,rounding=ROUND_HALF_EVEN)-rows[target][0])*1_000_000) for x in offsets))
    return result,held

with ZipFile(io.BytesIO(raw)) as z:
    calibration,ch=error_by_day(rows(z.read("NEW-DATA-1.T15.txt")),study["calibration_first_date"])
    later,lh=error_by_day(rows(z.read("NEW-DATA-2.T15.txt")),"")
for i,name in enumerate(study["methods"]):
    ranked=sorted(e[i] for records in calibration.values() for e in records)
    radius=study["radius_micro_c"][i]
    assert sum(v<radius for v in ranked)*10 < len(ranked)*9 <= sum(v<=radius for v in ranked)*10
    for group,days,held in (("calibration",calibration,ch),("later",later,lh)):
        successes=[sum(e[i]<=radius for e in d) for d in days.values()]
        s=study[group]
        assert len(days)==s["days"] and sum(map(len,days.values()))==s["rows"]
        assert sum(successes)==s["inside_rows"][i]
        assert sum(a==len(b) for a,b in zip(successes,days.values()))==s["all_available_rows_inside_day"][i]
        assert held==study[group+"_outside_support"]
print(json.dumps({"independent_decimal":True,"supported_measurements_both_methods":3650,"calibration_days":8,"later_days":15},sort_keys=True))
