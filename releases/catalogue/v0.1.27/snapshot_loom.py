#!/usr/bin/env python3
"""SnapshotLoom: deterministic keyed CSV snapshots and drift reports."""
import argparse
import csv
import hashlib
import io
import json
import re
from pathlib import Path

MAX_BYTES=16*1024*1024
MAX_ROWS=100_000
MAX_COLUMNS=128
MAX_FIELD=16_384
IDENT=re.compile(r"[A-Za-z_][A-Za-z0-9_.-]{0,99}\Z")
DIGEST=re.compile(r"[0-9a-f]{64}\Z")


def digest(item):
    return hashlib.sha256(json.dumps(item,ensure_ascii=False,sort_keys=True,
        separators=(",",":")).encode("utf-8")).hexdigest()


def load_snapshot(path, keys):
    if not keys or len(set(keys))!=len(keys) or any(not IDENT.fullmatch(k) for k in keys):
        raise ValueError("unique key column names are required")
    with Path(path).open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("CSV exceeds 16 MiB")
    rd=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    head=next(rd,None)
    if not head or len(head)>MAX_COLUMNS or len(set(head))!=len(head) or any(not IDENT.fullmatch(k) for k in head):
        raise ValueError("CSV must have unique valid headers")
    cols=sorted(head)
    if not set(keys)<=set(cols):
        raise ValueError("key columns missing from CSV header")
    rows={}
    for line,cells in enumerate(rd,2):
        if len(rows)>=MAX_ROWS or len(cells)!=len(head) or any(len(v)>MAX_FIELD for v in cells):
            raise ValueError(f"invalid CSV row {line} or row limit exceeded")
        values=dict(zip(head,cells))
        key=tuple(values[k] for k in keys)
        if any(k=="" for k in key) or key in rows:
            raise ValueError(f"empty or duplicate key at CSV record {line}")
        rows[key]=values
    h=hashlib.sha256()
    h.update(("snapshotloom.v1:"+digest([cols,keys])+"\n").encode("ascii"))
    for k in sorted(rows):
        h.update((digest(rows[k])+"\n").encode("ascii"))
    return dict(columns=cols,key_columns=keys,rows=rows,raw_sha256=hashlib.sha256(raw).hexdigest(),
                snapshot_sha256=h.hexdigest())


def describe(s):
    return {**{k:v for k,v in s.items() if k!="rows"},"row_count":len(s["rows"])}


def compare(before,after,include_values=False):
    a,b=before["rows"],after["rows"]
    ac,bc=set(before["columns"]),set(after["columns"])
    common=sorted(ac&bc)
    cols={"added":sorted(bc-ac),"removed":sorted(ac-bc)}
    def row_ref(key,row):
        result={"key_sha256":digest(key),"row_sha256":digest(row)}
        if include_values:
            result["key"]=list(key)
            result["values"]=row
        return result
    added=[row_ref(k,b[k]) for k in sorted(b.keys()-a.keys())]
    removed=[row_ref(k,a[k]) for k in sorted(a.keys()-b.keys())]
    changed=[];counts={}
    for key in sorted(a.keys()&b.keys()):
        diff=[c for c in common if a[key][c]!=b[key][c]]
        if not diff:
            continue
        for c in diff:
            counts[c]=counts.get(c,0)+1
        entry={"key_sha256":digest(key),"before_row_sha256":digest(a[key]),
               "after_row_sha256":digest(b[key]),"columns":diff}
        if include_values:
            entry["key"]=list(key)
            entry["values"]={c:{"before":a[key][c],"after":b[key][c]} for c in diff}
        changed.append(entry)
    return {"schema":"snapshotloom.diff.v1","before":describe(before),"after":describe(after),
            "schema_drift":cols,"added":added,"removed":removed,"changed":changed,
            "totals":{"added":len(added),"removed":len(removed),"changed":len(changed)},
            "changes_per_column":counts}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="mode",required=True)
    s=sub.add_parser("snapshot");s.add_argument("csv")
    d=sub.add_parser("compare");d.add_argument("before");d.add_argument("after")
    for a in [s,d]:
        a.add_argument("--key",action="append",required=True,help="key column; repeat for composite key")
    d.add_argument("--expect-before-sha256")
    d.add_argument("--include-values",action="store_true",help="include source values in output; default hashes only")
    d.add_argument("--fail-on-drift",action="store_true")
    a=p.parse_args(argv)
    try:
        if a.mode=="snapshot":
            result=describe(load_snapshot(a.csv,a.key))
        else:
            before=load_snapshot(a.before,a.key)
            expected=a.expect_before_sha256
            if expected is not None and (not DIGEST.fullmatch(expected) or expected!=before["snapshot_sha256"]):
                raise ValueError("baseline semantic hash does not match expected SHA-256")
            result=compare(before,load_snapshot(a.after,a.key),a.include_values)
    except (OSError,ValueError,csv.Error) as exc:
        p.exit(2,f"SnapshotLoom: {exc}\n")
    print(json.dumps(result,indent=2,ensure_ascii=True))
    if a.mode=="compare" and a.fail_on_drift and (any(result["totals"].values()) or
                                                  any(result["schema_drift"].values())):
        return 3
    return 0


if __name__=="__main__":
    raise SystemExit(main())
