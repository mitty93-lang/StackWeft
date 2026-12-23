"""Atomically submit an approved set of native local inference batches."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
from contextlib import nullcontext
import localbatch as lb
DDL="CREATE TABLE submission_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def parse(raw):
    d=lb.decode(raw);lb.fields(d,("schema","jobs"))
    if d["schema"]!="stackweft.group-submit.v1" or type(d["jobs"])is not list or not 2<=len(d["jobs"])<=32:raise ValueError("two to 32 jobs required")
    items=[];seen=set()
    for v in d["jobs"]:
        lb.fields(v,("job","model","input"));j,n=lb.nz(v["job"]),lb.nz(v["model"])
        if j in seen:raise ValueError("duplicate job")
        seen.add(j);b=lb.enc(v["input"]);items.append((j,n,b,lb.digest(b),v["input"]))
    return items
def checked(c,row,pin,items):
    b=bytes(row["receipt"])
    if lb.digest(b)!=row["receipt_sha256"]:raise ValueError("submission receipt digest mismatch")
    r=lb.decode(b);lb.fields(r,("schema","plan_sha256","jobs"))
    if r["schema"]!="stackweft.group-submit-result.v1" or r["plan_sha256"]!=pin or len(r["jobs"])!=len(items):raise ValueError("submission receipt binding mismatch")
    for (j,n,body,h,_),x in zip(items,r["jobs"]):
        lb.fields(x,("job","model","version","input_sha256","rows","model_pin"))
        q=lb.jo(c,j)
        if (x["job"],x["model"],x["input_sha256"],x["version"],x["rows"])!=(j,n,h,q["version"],q["row_count"]) or (q["name"],q["fingerprint"])!=(n,h):raise ValueError("job receipt mismatch")
        m=lb.lookup(c,n,q["version"])
        if x["model_pin"]!=m["pin"]:raise ValueError("registry pin mismatch")
        mf=lb.manifest(bytes(m["manifest"]),m["pin"]);lb.verify_contents(mf,lb.zip_read(bytes(m["contents"]),mf))
        if q["status"]=="queued" and bytes(q["body"])!=body:raise ValueError("queued input mismatch")
        if q["status"]=="complete":
            prior=lb.result(c,j)["receipt"]
            if prior["model_manifest_sha256"]!=x["model_pin"] or prior["rows"]!=x["rows"]:raise ValueError("completed receipt mismatch")
    return r
def submit(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("approved packet digest mismatch")
    items=parse(raw)
    with (nullcontext() if c.in_transaction else lb.tx(c)):
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='submission_receipt'").fetchone()
        if table is None:c.execute(DDL)
        elif tuple(table)!=("table",DDL):raise ValueError("unsupported receipt table")
        r=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pin,)).fetchone()
        if r is not None:return checked(c,r,pin,items)
        prepared=[]
        for j,n,b,h,data in items:
            if c.execute("SELECT 1 FROM job WHERE id=?",(j,)).fetchone():raise ValueError("job ID already belongs to a submission")
            a=c.execute("SELECT version FROM active WHERE name=?",(n,)).fetchone()
            if a is None:raise ValueError("model has no active version")
            v=a[0];row=lb.lookup(c,n,v);m,q=lb.stored(row);k=len(q.inputs(data))
            prepared.append((j,n,v,b,h,k,row["pin"]))
        jobs=[]
        for j,n,v,b,h,k,m in prepared:
            c.execute("INSERT INTO job(id,name,version,fingerprint,row_count,body,status) VALUES(?,?,?,?,?,?,'queued')",(j,n,v,h,k,b))
            jobs.append({"job":j,"model":n,"version":v,"input_sha256":h,"rows":k,"model_pin":m})
        r={"schema":"stackweft.group-submit-result.v1","plan_sha256":pin,"jobs":jobs};b=lb.enc(r)
        c.execute("INSERT INTO submission_receipt VALUES(?,?,?)",(pin,b,lb.digest(b)))
        return checked(c,c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pin,)).fetchone(),pin,items)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path);p.add_argument("--pin",required=True);z=p.parse_args();c=None
    try:
        c=lb.open_db(z.workspace);r=submit(c,lb.bounded(z.packet),z.pin);sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
