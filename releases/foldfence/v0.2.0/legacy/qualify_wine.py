#!/usr/bin/env python3
"""Reproduce FoldFence qualification from the exact UCI Wine Quality source ZIP."""
from argparse import ArgumentParser
from collections import defaultdict
from contextlib import closing
import csv
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import sys
from zipfile import ZipFile
from foldfence import ATTR, audit

ARCHIVE="3ed56667f4b828242bd732d7d1dd7f2861e54432239d7fa63877014cbb0304d4"

def run(archive, fixture):
    with Path(archive).open("rb") as f:
        raw=f.read(2*1024*1024)
    if hashlib.sha256(raw).hexdigest()!=ARCHIVE:
        raise ValueError("UCI Wine Quality archive SHA-256 mismatch")
    with ZipFile(io.BytesIO(raw)) as z:
        red=z.read("winequality-red.csv")
    records=list(csv.reader(io.StringIO(red.decode()),delimiter=";"))
    keys=records[0][:-1]
    header=records[0]+["demo_fold"]
    measured=records[1:]
    full=[r+["train" if i%2 else "test"] for i,r in enumerate(measured,1)]
    groups=defaultdict(list)
    for n,r in enumerate(measured,1):
        groups[tuple(r[:-1])].append(n)
    clean=next(rows for rows in groups.values() if len(rows)>1 and len({measured[i-1][-1] for i in rows})==1)
    reduced=defaultdict(list)
    for i,row in enumerate(measured,1):
        reduced[row[0]].append(i)
    p1,p2=next((rows[0],i) for rows in reduced.values() for i in rows[1:]
               if measured[i-1][-1]!=measured[rows[0]-1][-1])
    labels=[p1,p2]
    unique=next(rows for rows in groups.values() if len(rows)==1)
    selected=sorted(set([*clean,*labels,*unique]))
    marker={clean[0]:"train",clean[1]:"test"}
    excerpt=[measured[i-1]+[marker.get(i,"train")] for i in selected]
    if fixture:
        with Path(fixture).open("w", encoding="utf-8", newline="") as f:
            csv.writer(f,delimiter=";",lineterminator="\n").writerows([header,*excerpt])
    with closing(sqlite3.connect(":memory:")) as d:
        _,all_result=audit(d,iter([header,*full]),keys,"quality","demo_fold")
    with closing(sqlite3.connect(":memory:")) as d:
        _,unsplit=audit(d,iter([records[0],*measured]),keys,"quality",None)
    with closing(sqlite3.connect(":memory:")) as d:
        _,demo=audit(d,iter([header,*excerpt]),keys,"quality","demo_fold")
    with closing(sqlite3.connect(":memory:")) as d:
        _,reduced_demo=audit(d,iter([header,*excerpt]),keys[:1],"quality",None)
    return {"archive_sha256":ARCHIVE,"red_csv_sha256":hashlib.sha256(red).hexdigest(),
            "excerpt_source_rows":selected,"full_derived_alternating_split":all_result["summary"],
            "full_without_split":unsplit["summary"],"excerpt":demo["summary"],"excerpt_reduced_key":reduced_demo["summary"]}

if __name__=="__main__":
    print(ATTR,file=sys.stderr)
    p=ArgumentParser(description=__doc__)
    p.add_argument("archive");p.add_argument("--write-fixture")
    a=p.parse_args()
    try:
        print(json.dumps(run(a.archive,a.write_fixture),indent=2,sort_keys=True))
    except (ValueError,OSError) as e:
        p.exit(2,f"{e}\n")
