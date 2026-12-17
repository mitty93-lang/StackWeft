"""ClimateIndex: offline NOAA historical series snapshots and model references."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import statistics
import sys

AUTHOR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
DOI = "https://doi.org/10.7289/V5M32STR"
SOURCE = "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/national/time-series/110/tavg/1/0/1895-2024.csv"
SERIES = "NOAA NCEI Climate at a Glance monthly average temperature, contiguous US"
DEFAULT_DATA = Path(__file__).parent / "data" / "noaa-conus.csv"
DEFAULT_MODEL = Path(__file__).parent / "verified-run" / "weights.json"
METHODS = ("seasonal", "recent30", "linear", "linear20", "linear40", "pooled")
FIT_END = 1999
DEV_END = 2009
TEST_END = 2024

def format_json(x):
    return json.dumps(x, indent=2, sort_keys=True, allow_nan=False) + "\n"

def digest(b):
    return hashlib.sha256(b).hexdigest()

def canonical_hash(x):
    return digest(format_json(x).encode())

def period(key):
    if not re.fullmatch(r"[12][0-9]{3}-(0[1-9]|1[0-2])", key):
        raise ValueError("expected YYYY-MM")
    return int(key[:4])*12+int(key[5:])-1

def label(index):
    return f"{index//12:04d}-{index%12+1:02d}"

def source_table(path, pin=None):
    raw = path.read_bytes()
    if len(raw) > 2_000_000:
        raise ValueError("source exceeds 2 MB")
    h = digest(raw)
    if pin is not None and h != pin:
        raise ValueError("source SHA-256 mismatch")
    content = raw.decode("utf-8-sig").splitlines()
    if not content or not any("Contiguous U.S." in x or "Contiguous US" in x for x in content[:10]):
        raise ValueError("missing NOAA contiguous US series label")
    if not any("Average Temperature" in x for x in content[:10]):
        raise ValueError("missing average temperature series label")
    if not any("Units: Degrees Fahrenheit" in x for x in content[:10]):
        raise ValueError("missing NOAA Fahrenheit declaration")
    header = next((i for i,x in enumerate(content[:10]) if x.startswith("Date,Value")),None)
    if header is None:
        raise ValueError("missing NOAA Date,Value header")
    reader = csv.DictReader(io.StringIO("\n".join(content[header:])))
    out = {}
    for row in reader:
        stamp = row["Date"]
        if None in row or not re.fullmatch(r"[12][0-9]{5}",stamp or ""):
            raise ValueError("invalid NOAA date or column count")
        n = period(stamp[:4]+"-"+stamp[4:])
        x = float(row["Value"])
        if n in out or not math.isfinite(x) or not -70 <= x <= 120:
            raise ValueError("duplicate month or out-of-range temperature")
        out[n] = x
    keys = sorted(out)
    if not keys or keys != list(range(keys[0],keys[-1]+1)):
        raise ValueError("empty series or missing month")
    return h,out

def fit(rows, end):
    if not rows or min(rows)//12 > end-39:
        raise ValueError("fit window needs 40 years")
    groups = [[(n//12-end,t) for n,t in sorted(rows.items()) if n%12==m and n//12<=end] for m in range(12)]
    means = [statistics.mean(t for _,t in g) for g in groups]
    def slopes(g):
        x = statistics.mean(a for a,_ in g)
        y = statistics.mean(b for _,b in g)
        slope = sum((a-x)*(b-y) for a,b in g)/sum((a-x)**2 for a,_ in g)
        return (y-slope*x,slope)
    fits = {}
    fits["seasonal"] = [[v,0.0] for v in means]
    fits["recent30"] = [[statistics.mean(t for a,t in g if a>=-29),0.0] for g in groups]
    for key, yrs in (("linear",None),("linear20",20),("linear40",40)):
        fits[key] = [slopes([(a,t) for a,t in g if yrs is None or a>=-(yrs-1)]) for g in groups]
    centered = [(a-statistics.mean(aa for aa,_ in g), t-means[i]) for i,g in enumerate(groups) for a,t in g]
    _,ps = slopes(centered)
    fits["pooled"] = [[means[i]-ps*statistics.mean(a for a,_ in g),ps] for i,g in enumerate(groups)]
    return {k:[[round(a,9),round(b,9)] for a,b in vals] for k,vals in fits.items()}

def prediction(coeffs, month, end):
    a,b=coeffs[month%12]
    return round(a + b*(month//12-end),8)

def score(fits, rows, end, lo, hi):
    sample = [(n,t) for n,t in sorted(rows.items()) if lo<=n//12<=hi]
    if len(sample)!=(hi-lo+1)*12:
        raise ValueError("split missing rows")
    return {"rows":len(sample),"sha256":canonical_hash([[label(n),t] for n,t in sample]),
            "mae_f":{k:round(statistics.mean(abs(t-prediction(v,n,end)) for n,t in sample),8)
            for k,v in fits.items()}}

def load_model(path):
    data = path.read_bytes()
    if len(data)>50_000:
        raise ValueError("invalid model length")
    w=json.loads(data)
    if not isinstance(w,dict) or set(w)!={"schema","attribution","source_sha256","default","fit_end","test_end","coefficients"}:
        raise ValueError("invalid model metadata")
    co=w["coefficients"]
    if w["schema"]!="climateindex.weights.v1" or w["attribution"]!=AUTHOR or not isinstance(w["source_sha256"],str) or not re.fullmatch("[0-9a-f]{64}",w["source_sha256"]) or w["fit_end"]!=DEV_END or w["test_end"]!=TEST_END or w["default"] not in METHODS or not isinstance(co,dict) or set(co)!=set(METHODS):
        raise ValueError("invalid model identity")
    for a in co.values():
        if not isinstance(a,list) or len(a)!=12 or any(not isinstance(x,list) or len(x)!=2 or any(type(v) not in (float,int) or not math.isfinite(v) or abs(v)>500 for v in x) for x in a):
            raise ValueError("invalid monthly coefficients")
    return w,digest(data)

def catalogue(h,rows):
    return {"schema":"climateindex.catalogue.v1","source":{"name":SERIES,"doi":DOI,
            "download":SOURCE,"sha256":h,"attribution":"NOAA National Centers for Environmental Information"},
            "variable":"area-averaged monthly air temperature","unit":"degF","frequency":"monthly",
            "coverage":{"start":label(min(rows)),"end":label(max(rows)),"rows":len(rows),
            "maximum_gap_months":0},"maintainer":AUTHOR}

def extract(h,rows,start,end,w=None,weight_pin=None):
    a,b=period(start),period(end)
    if a>b or a<min(rows) or b>max(rows):
        raise ValueError("slice outside complete recorded range")
    if w and (w["source_sha256"]!=h or a//12<=w["fit_end"] or b//12>w["test_end"]):
        raise ValueError("model slice outside frozen evaluation interval or wrong source digest")
    result=[]
    for n in range(a,b+1):
        r={"month":label(n),"observed_f":rows[n]}
        if w:
            ref=prediction(w["coefficients"][w["default"]],n,w["fit_end"])
            r.update(reference_f=ref,difference_f=round(rows[n]-ref,8))
        result.append(r)
    return {"schema":"climateindex.slice.v1","source_sha256":h,"weights_sha256":weight_pin,
            "unit":"degF","series":SERIES,"doi":DOI,"start":start,"end":end,
            "rows_sha256":canonical_hash(result),"rows":result}

def train(path,out):
    h,rows=source_table(path)
    if min(rows)!=period("1895-01") or max(rows)!=period("2024-12"):
        raise ValueError("training requires entire frozen 1895–2024 vintage")
    initial={n:t for n,t in rows.items() if n//12<=FIT_END}
    refit={n:t for n,t in rows.items() if n//12<=DEV_END}
    dev=score(fit(initial,FIT_END),rows,FIT_END,FIT_END+1,DEV_END)
    best=min(METHODS,key=lambda m:(dev["mae_f"][m],METHODS.index(m)))
    co=fit(refit,DEV_END)
    w={"schema":"climateindex.weights.v1","source_sha256":h,"attribution":AUTHOR,
       "fit_end":DEV_END,"test_end":TEST_END,"default":best,"coefficients":co}
    ev={"source_sha256":h,"training_rows":len(initial),"refit_rows":len(refit),"selection":best,
        "development":dev,"holdout":score(co,rows,DEV_END,DEV_END+1,TEST_END)}
    names={"weights.json":w,"evaluation.json":ev,"catalogue.json":catalogue(h,rows)}
    names["example-slice.json"]=extract(h,rows,"2023-10","2024-03",w,digest(format_json(w).encode()))
    out.mkdir()
    for name,x in names.items():
        (out/name).write_text(format_json(x),encoding="utf8")
    return ev

def main(args=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    a=sub.add_parser("train");a.add_argument("data",type=Path);a.add_argument("out",type=Path)
    a=sub.add_parser("catalog");a.add_argument("--data",type=Path,default=DEFAULT_DATA);a.add_argument("--sha256")
    a=sub.add_parser("slice");a.add_argument("start");a.add_argument("end")
    a.add_argument("--data",type=Path,default=DEFAULT_DATA);a.add_argument("--sha256")
    a.add_argument("--reference",action="store_true");a.add_argument("--weights",type=Path,default=DEFAULT_MODEL)
    a=sub.add_parser("check");a.add_argument("slice",type=Path);a.add_argument("--data",type=Path,default=DEFAULT_DATA);a.add_argument("--weights",type=Path,default=DEFAULT_MODEL)
    from vintage_audit import options
    for command in ("vintage-audit","vintage-verify"):
        options(sub.add_parser(command),command)
    z=p.parse_args(args)
    try:
        if z.cmd in ("vintage-audit","vintage-verify"):
            from vintage_audit import run
            ans=run(z)
        elif z.cmd=="train":
            ans=train(z.data,z.out)
        elif z.cmd=="catalog":
            ans=catalogue(*source_table(z.data,z.sha256))
        elif z.cmd=="slice":
            h,rows=source_table(z.data,z.sha256)
            w,wh=load_model(z.weights) if z.reference else (None,None)
            ans=extract(h,rows,z.start,z.end,w,wh)
        else:
            old=json.loads(z.slice.read_text())
            h,rows=source_table(z.data,old["source_sha256"])
            w,wh=load_model(z.weights) if old["weights_sha256"] else (None,None)
            expected=extract(h,rows,old["start"],old["end"],w,wh)
            if format_json(old)!=format_json(expected):
                raise ValueError("stored slice fails exact source/model replay")
            ans={"status":"verified","rows":len(expected["rows"]),"rows_sha256":expected["rows_sha256"]}
        print(format_json(ans),end="")
        return 0
    except (ValueError,TypeError,OSError,KeyError,ArithmeticError,AttributeError) as exc:
        print(f"ClimateIndex: {exc}",file=sys.stderr)
        return 2

if __name__=="__main__":
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    raise SystemExit(main())

