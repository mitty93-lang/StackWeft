#!/usr/bin/env python3
"""StackWeft FoldFence: exact dataset deduplication with split leakage review."""
import argparse
from contextlib import closing
import csv
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MAX_BYTES = 128 * 1024 * 1024
MAX_ROWS = 1000000
MAX_COLS = 256

def csv_rows(path, delimiter):
    path = Path(path)
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError("expected a regular CSV file at most 128 MiB")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        r = csv.reader(f, delimiter=delimiter, strict=True)
        header = next(r, None)
        if (not header or len(header)>MAX_COLS or any(not k for k in header) or
            len(set(header))!=len(header)):
            raise ValueError("CSV header must have 1–256 unique nonempty fields")
        yield header
        for i, row in enumerate(r, 1):
            if i>MAX_ROWS or len(row)!=len(header):
                raise ValueError(f"data row {i}: invalid width or row limit exceeded")
            yield row

def validate(header,key,label,split):
    reserved = [k for k in (label,split) if k is not None]
    if (not key or len(set(key))!=len(key) or any(k not in header for k in key+reserved)
        or len(set(reserved))!=len(reserved) or set(reserved)&set(key)):
        raise ValueError("key columns must exist and be distinct from label and split")

def audit(db,rows,key,label,split):
    header = next(rows)
    key=key if key is not None else [k for k in header if k not in (label,split)]
    validate(header,key,label,split)
    idx = [header.index(k) for k in key]
    li=header.index(label) if label else None
    si=header.index(split) if split else None
    db.execute("create table r (row_id integer primary key, feature_key text not null, label text not null, split text not null, fields text not null)")
    db.execute("create table keep (row_id integer primary key)")
    def records():
        for k,row in enumerate(rows,1):
            label_value = row[li] if li is not None else ""
            split_value = row[si] if si is not None else ""
            if any(not row[j].strip() for j in idx) or li is not None and not label_value.strip() or si is not None and not split_value.strip():
                raise ValueError(f"data row {k}: missing key, label, or split value")
            yield k,json.dumps([row[j] for j in idx],ensure_ascii=False,separators=(",",":")),label_value,split_value,json.dumps(row,ensure_ascii=False)
    with db:
        db.executemany("insert into r values (?,?,?,?,?)", records())
        db.execute("create index by_key on r(feature_key,row_id)")
    total=db.execute("select count(*) from r").fetchone()[0]
    if not total:
        raise ValueError("input has no data rows")
    counts={"input_rows":total,"retained_rows":0,"duplicate_rows_removed":0,
            "quarantined_rows":0,"duplicate_groups":0,"cross_split_groups":0,"conflicting_label_groups":0}
    review=[]
    # Aggregate in SQLite. Count early enough to keep one proposal per unique safe key.
    for feature_key,count,first,last,nlabels,nsplits in db.execute(
            "select feature_key,count(*),min(row_id),max(row_id),count(distinct label),count(distinct split) "
            "from r group by feature_key order by min(row_id)"):
        conflict=nlabels>1
        leaks=nsplits>1
        if count>1:
            counts["duplicate_groups"]+=1
        if conflict or leaks:
            counts["quarantined_rows"]+=count
            counts["conflicting_label_groups"]+=conflict
            counts["cross_split_groups"]+=leaks
            review.append({"first_row":first,"last_row":last,"rows":count,
                           "row_ids":[i for (i,) in db.execute("select row_id from r where feature_key=? order by row_id",(feature_key,))],
                           "label_conflict":conflict,"cross_split":leaks})
        else:
            db.execute("insert into keep values (?)",(first,))
            counts["retained_rows"]+=1
            counts["duplicate_rows_removed"]+=count-1
    return header,{"schema":"stackweft.foldfence.v1","key_columns":key,"label_column":label,"split_column":split,
                   "summary":counts,"review":review}

def main(argv=None):
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_path")
    keys=p.add_mutually_exclusive_group(required=True)
    keys.add_argument("--key",action="append",help="repeat for every feature key column")
    keys.add_argument("--all-features",action="store_true",help="all columns except designated label and split")
    p.add_argument("--label")
    p.add_argument("--split")
    p.add_argument("--delimiter",choices=(",", ";", "|", "\t"),default=",")
    p.add_argument("--format",choices=("json","csv"),default="json")
    p.add_argument("--require-no-quarantine",action="store_true")
    a=p.parse_args(argv)
    try:
        csv.field_size_limit(128*1024)
        with tempfile.TemporaryDirectory(prefix="foldfence-") as work, closing(sqlite3.connect(Path(work)/"run.sqlite")) as db:
            header,report=audit(db,csv_rows(a.csv_path,a.delimiter),a.key,a.label,a.split)
            if a.format=="json":
                print(json.dumps(report,indent=2,sort_keys=True))
            else:
                w=csv.writer(sys.stdout,delimiter=a.delimiter,lineterminator="\n")
                w.writerow(header)
                for (row,) in db.execute("select r.fields from keep join r using(row_id) order by row_id"):
                    w.writerow(json.loads(row))
    except (OSError,csv.Error,ValueError,sqlite3.Error) as exc:
        p.exit(2,f"{exc}\n")
    return 3 if a.require_no_quarantine and report["summary"]["quarantined_rows"] else 0

if __name__=="__main__":
    raise SystemExit(main())
