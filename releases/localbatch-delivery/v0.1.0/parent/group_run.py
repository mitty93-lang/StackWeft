"""Atomically commit all unfinished jobs for one approved native LocalBatch group."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
from contextlib import nullcontext
import localbatch as lb
import group_submit as gs

def run(c,raw,pin,receipt_pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("approved packet digest mismatch")
    lb.pin(receipt_pin);items=gs.parse(raw)
    with (nullcontext() if c.in_transaction else lb.tx(c)):
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='submission_receipt'").fetchone()
        if table is None or tuple(table)!=("table",gs.DDL):raise ValueError("submission receipt unavailable")
        row=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pin,)).fetchone()
        if row is None or lb.digest(bytes(row["receipt"]))!=receipt_pin:raise ValueError("approved submission receipt mismatch")
        group=gs.checked(c,row,pin,items);prepared=[];results=[]
        for (j,n,body,h,data),g in zip(items,group["jobs"]):
            q=lb.jo(c,j);m=lb.lookup(c,n,q["version"])
            if q["status"]=="queued":
                mf,a=lb.stored(m)
            else:
                mf=lb.manifest(bytes(m["manifest"]),m["pin"])
                a=lb.make_adapter(mf,lb.zip_read(bytes(m["contents"]),mf))
            out=lb.enc(a.score(data))
            if len(out)>lb.LIMIT or len(a.inputs(data))!=g["rows"]:raise ValueError("result size or row binding mismatch")
            receipt={"job":j,"model":n,"version":g["version"],"input_sha256":h,"result_sha256":lb.digest(out),
                     "model_manifest_sha256":g["model_pin"],"data_source_sha256":mf["provenance_sha256"],"rows":g["rows"],"adapter":mf["adapter"],"status":"complete"}
            if q["status"]=="queued":
                prepared.append((j,out,lb.enc(receipt)))
            elif bytes(q["result"])!=out or bytes(q["receipt"])!=lb.enc(receipt):
                raise ValueError("completed member failed exact native replay")
            results.append(receipt)
        # Write only after all native members have passed, all in one durable transaction.
        for j,o,r in prepared:
            x=c.execute("UPDATE job SET body=NULL,result=?,receipt=?,status='complete' WHERE id=? AND status='queued'",(o,r,j))
            if x.rowcount!=1:raise ValueError("group member changed")
        for receipt in results:
            if lb.result(c,receipt["job"])["receipt"]!=receipt:raise ValueError("committed receipt mismatch")
        return {"schema":"stackweft.group-run.v1","submission_sha256":pin,"submission_receipt_sha256":receipt_pin,"job_count":len(results),"rows":sum(x["rows"] for x in results),"receipts":results}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path);p.add_argument("--pin",required=True);p.add_argument("--receipt-pin",required=True);a=p.parse_args();c=None
    try:
        c=lb.open_db(a.workspace);r=run(c,lb.bounded(a.packet),a.pin,a.receipt_pin);sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,TypeError,KeyError,OverflowError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
