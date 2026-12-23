"""Complete a reviewed local native promotion and first group execution atomically."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import promote_admit as pa
import group_run as gr
DDL="CREATE TABLE promote_execute_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def apply(c,before,after,policy,plan,promotion,packet,admission,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval digest mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","combined_admission_sha256"))
    if a["schema"]!="stackweft.promote-execute.v1" or lb.digest(admission)!=lb.pin(a["combined_admission_sha256"]):raise ValueError("approval binding mismatch")
    with lb.tx(c):
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='promote_execute_receipt'").fetchone()
        if t is None:c.execute(DDL)
        elif tuple(t)!=("table",DDL):raise ValueError("receipt table mismatch")
        prior=c.execute("SELECT * FROM promote_execute_receipt WHERE pin=?",(pin,)).fetchone()
        if prior is None and c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='promote_admit_receipt'").fetchone() and c.execute("SELECT 1 FROM promote_admit_receipt WHERE pin=?",(a["combined_admission_sha256"],)).fetchone():raise ValueError("admission already completed outside this approved transaction")
        r=pa.apply(c,before,after,policy,plan,promotion,packet,admission,a["combined_admission_sha256"])
        result=gr.run(c,packet,lb.digest(packet),r["submission_receipt_sha256"])
        out={"schema":"stackweft.promote-execute-result.v1","approval_sha256":pin,"promotion_admission":r,"execution":result};b=lb.enc(out)
        if prior is None:c.execute("INSERT INTO promote_execute_receipt VALUES(?,?,?)",(pin,b,lb.digest(b)))
        elif bytes(prior["receipt"])!=b or prior["receipt_sha256"]!=lb.digest(b):raise ValueError("execution receipt mismatch")
        return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);keys=("before","after","policy","plan","promotion","packet","admission","approval")
    for k in keys:p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(apply(c,*[lb.bounded(getattr(a,k)) for k in keys],a.pin)))
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
