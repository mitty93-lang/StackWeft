#!/usr/bin/env python3
"""Build, verify and score the StackWeft MetroHour benchmark."""
# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
from collections import defaultdict
from datetime import datetime,timedelta
import argparse,csv,gzip,hashlib,io,json,re,statistics,sys
from pathlib import Path
from zipfile import ZipFile

QUALIFIED_ARCHIVE="b99aeabcbd6cc86f642da3a79d90883425798f58abd3b3302da2fa19dda73768"
QUALIFIED_MEMBER="0b3679ac15173f79c6dc6c5ef8a0798d806fa5c5d7f05c84a5fa711bd1b05f07"
CSV_MEMBER="Metro_Interstate_Traffic_Volume.csv.gz"
SPLIT={
 "train":("2018-04-02T00:00:00","2018-05-28T00:00:00"),
 "validation":("2018-05-28T00:00:00","2018-06-11T00:00:00"),
 "test":("2018-06-11T00:00:00","2018-06-25T00:00:00"),
}
HEADER=["source_local_hour","vehicles"]
ROOT=Path(__file__).resolve().parent

def hash_bytes(buf):
    return hashlib.sha256(buf).hexdigest()

def hours():
    return {k:tuple(map(datetime.fromisoformat,w)) for k,w in SPLIT.items()}

def canon_count(value):
    if not isinstance(value,str) or not re.fullmatch(r"(?:0|[1-9][0-9]{0,5})",value):
        raise ValueError("invalid vehicle-count representation")
    return int(value)

def derive(archive):
    with archive.open("rb") as f:
        raw=f.read(1_000_001)
    if len(raw)>1_000_000 or hash_bytes(raw)!=QUALIFIED_ARCHIVE:
        raise ValueError("source archive SHA-256 mismatch")
    with ZipFile(io.BytesIO(raw)) as z:
        if z.namelist()!=[CSV_MEMBER]:
            raise ValueError("unexpected source archive members")
        member=z.read(CSV_MEMBER)
    if hash_bytes(member)!=QUALIFIED_MEMBER:
        raise ValueError("source member SHA-256 mismatch")
    with gzip.GzipFile(fileobj=io.BytesIO(member)) as file:
        expanded=file.read(16_000_001)
    if len(expanded)>16_000_000:
        raise ValueError("source CSV exceeds bound")
    reader=csv.DictReader(io.StringIO(expanded.decode("utf-8"),newline=""))
    limits=hours()
    out={key:{} for key in SPLIT}
    repeated=defaultdict(int); total=0
    for row in reader:
        total+=1
        t=datetime.fromisoformat(row["date_time"])
        if t.minute or t.second or t.microsecond or t.tzinfo is not None:
            raise ValueError("source hour is not a naive whole hour")
        for key,(start,end) in limits.items():
            if start<=t<end:
                n=canon_count(row["traffic_volume"])
                if t in out[key]:
                    if out[key][t]!=n:
                        raise ValueError(f"conflicting labels at {t.isoformat()}")
                    repeated[key]+=1
                out[key][t]=n
                break
    if total!=48204:
        raise ValueError("unexpected upstream row count")
    return {k:sorted(v.items()) for k,v in out.items()}, dict(repeated)

def serialize(rows):
    s=io.StringIO(newline="")
    writer=csv.writer(s,lineterminator="\n")
    writer.writerow(HEADER)
    writer.writerows((t.isoformat(),n) for t,n in rows)
    return s.getvalue().encode("ascii")

def stats(rows,s,e):
    return {"rows":len(rows),"missing_clock_hours":int((e-s)/timedelta(hours=1))-len(rows),
            "sha256":hash_bytes(serialize(rows)),"window_inclusive":s.isoformat(),"window_exclusive":e.isoformat()}

def rebuild(archive,target):
    rows,repeats=derive(archive); target.mkdir()
    info={}
    for k,(start,end) in hours().items():
        (target/(k+".csv")).write_bytes(serialize(rows[k]))
        info[k]=stats(rows[k],start,end)|{"repeated_source_rows_collapsed":repeats.get(k,0)}
    (target/"split-manifest.json").write_text(json.dumps({"source_sha256":QUALIFIED_ARCHIVE,"splits":info},sort_keys=True,indent=2)+"\n")

def verify(data):
    fixed=json.loads((ROOT/"data/split-manifest.json").read_text())
    given=json.loads((data/"split-manifest.json").read_text())
    if fixed!=given:
        raise ValueError("release split manifest mismatch")
    limits=hours(); out={}
    for k,(s,e) in limits.items():
        p=data/(k+".csv")
        with p.open("rb") as f: raw=f.read(1_000_001)
        if len(raw)>1_000_000 or hash_bytes(raw)!=fixed["splits"][k]["sha256"]:
            raise ValueError(f"{k} CSV checksum mismatch")
        reader=csv.reader(io.StringIO(raw.decode("ascii"),newline=""),strict=True)
        if next(reader,None)!=HEADER:
            raise ValueError("unexpected derived header")
        rows=[]
        for t,n in reader:
            clock=datetime.fromisoformat(t)
            if t!=clock.isoformat() or not s<=clock<e or clock.minute or clock.second or clock.microsecond:
                raise ValueError(f"noncanonical or out-of-window {k} timestamp")
            if rows and clock<=rows[-1][0]:
                raise ValueError(f"{k} timestamp order or duplication")
            rows.append((clock,canon_count(n)))
        summary=stats(rows,s,e); published=fixed["splits"][k]
        if not rows or any(published[key]!=v for key,v in summary.items()):
            raise ValueError(f"split summary mismatch: {k}")
        out[k]=rows
    return out

def baseline(rows):
    global_median=statistics.median(n for _,n in rows["train"])
    by_clock=defaultdict(list)
    hour_index=lambda t:(t.weekday(),t.hour)
    for t,n in rows["train"]:
        by_clock[hour_index(t)].append(n)
    medians={k:statistics.median(v) for k,v in by_clock.items()}
    result={"method":"train-only median by weekday and source clock hour",
            "fallback":"train global median","train_clock_bins":len(medians),"train_global_median":global_median,
            "metrics":{}}
    for key in ("validation","test"):
        vals=rows[key]
        result["metrics"][key]={
          "hours":len(vals),
          "hour_of_week_mae_vehicles":sum(abs(n-medians.get(hour_index(t),global_median)) for t,n in vals)/len(vals),
          "global_median_mae_vehicles":sum(abs(n-global_median) for _,n in vals)/len(vals),
          "clock_bin_fallbacks":sum(hour_index(t) not in medians for t,_ in vals)}
    return result

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    c=p.add_subparsers(dest="command",required=True)
    for command in ("verify","baseline"):
        q=c.add_parser(command);q.add_argument("--data",type=Path,default=ROOT/"data")
    q=c.add_parser("rebuild");q.add_argument("archive",type=Path);q.add_argument("output",type=Path)
    a=p.parse_args(argv)
    try:
        if a.command=="rebuild":
            rebuild(a.archive,a.output)
            result={k:len(v) for k,v in verify(a.output).items()}
        else:
            rows=verify(a.data)
            result=baseline(rows) if a.command=="baseline" else {k:len(v) for k,v in rows.items()}
        print(json.dumps(result,sort_keys=True,indent=2))
        return 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as e:
        print(f"metrolane: {e}",file=sys.stderr);return 2

if __name__=="__main__":raise SystemExit(main())
