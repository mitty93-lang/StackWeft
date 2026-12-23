"""Export one complete, digest-bound LocalBatch submission without writing to its database."""
import argparse
from pathlib import Path
import sqlite3
import sys
import zipfile
import localbatch as lb
import group_submit as gs

MAX_EXPORT=32*lb.LIMIT
RECEIPT_FIELDS=("job","model","version","input_sha256","result_sha256","model_manifest_sha256","data_source_sha256","rows","adapter","status")
def open_read(path):
    if path.is_symlink() or not path.is_file():raise ValueError("existing nonsymlink workspace required")
    c=sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True,timeout=12,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA query_only=ON")
    c.execute("PRAGMA trusted_schema=OFF")
    if c.execute("PRAGMA user_version").fetchone()[0]!=1:
        c.close();raise ValueError("unsupported workspace")
    return c

def export(c,raw,pin,receipt_pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("approved packet digest mismatch")
    lb.pin(receipt_pin)
    items=gs.parse(raw)
    own_transaction=not c.in_transaction
    if own_transaction:c.execute("BEGIN")
    try:
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='submission_receipt'").fetchone()
        if table is None or tuple(table)!=("table",gs.DDL):raise ValueError("submission receipt unavailable")
        row=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pin,)).fetchone()
        if row is None:raise ValueError("no committed group submission")
        if lb.digest(bytes(row["receipt"]))!=receipt_pin:raise ValueError("approved receipt digest mismatch")
        group=gs.checked(c,row,pin,items)
        results=[]
        for (job,name,body,h,_),entry in zip(items,group["jobs"]):
            q=lb.jo(c,job)
            if q["status"]!="complete":raise ValueError("group has incomplete jobs")
            model=lb.lookup(c,name,q["version"])
            m=lb.manifest(bytes(model["manifest"]),model["pin"])
            a=lb.make_adapter(m,lb.zip_read(bytes(model["contents"]),m))
            native=lb.result(c,job);r=native["receipt"];out=native["result"]
            lb.fields(r,RECEIPT_FIELDS)
            expected={"job":job,"model":name,"version":entry["version"],"input_sha256":h,"result_sha256":lb.digest(bytes(q["result"])),
                      "model_manifest_sha256":entry["model_pin"],"data_source_sha256":m["provenance_sha256"],
                      "rows":entry["rows"],"adapter":m["adapter"],"status":"complete"}
            if r!=expected or type(r["rows"])is not int:raise ValueError("inconsistent result provenance")
            # Native replay also detects changed output + recomputed local receipt.
            if lb.enc(a.score(lb.decode(body)))!=bytes(q["result"]):raise ValueError("native result replay mismatch")
            results.append(native)
        out=lb.enc({"schema":"stackweft.group-export.v1","submission_sha256":pin,"submission_receipt_sha256":receipt_pin,
                    "job_count":len(results),"rows":sum(x["receipt"]["rows"] for x in results),"jobs":results})
        if len(out)>MAX_EXPORT:raise ValueError("group export exceeded size limit")
        return out
    finally:
        if own_transaction:c.rollback()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path)
    p.add_argument("--pin",required=True);p.add_argument("--receipt-pin",required=True)
    z=p.parse_args();c=None
    try:
        c=open_read(z.workspace);out=export(c,lb.bounded(z.packet),z.pin,z.receipt_pin)
        sys.stdout.buffer.write(out);return 0
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:
        p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
