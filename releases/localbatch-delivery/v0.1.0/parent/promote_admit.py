"""Atomically apply reviewed native promotion and admit its first pinned batch group."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
from contextlib import nullcontext
import localbatch as lb
import gated_promote as gate
import group_submit as gs
DDL="CREATE TABLE promote_admit_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def apply(c,before,after,policy,plan,promotion,packet,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval digest mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","promotion_approval_sha256","new_packet_sha256"))
    if a["schema"]!="stackweft.promote-admit.v1" or lb.digest(promotion)!=lb.pin(a["promotion_approval_sha256"]) or lb.digest(packet)!=lb.pin(a["new_packet_sha256"]):raise ValueError("approval binding mismatch")
    items=gs.parse(packet);models=lb.decode(plan)["models"];targets={x["name"]:(x["target"],x["target_pin"]) for x in models}
    if set(targets)!={x[1] for x in items}:raise ValueError("first batch must cover every reviewed model")
    with (nullcontext() if c.in_transaction else lb.tx(c)):
        row=c.execute("SELECT type,sql FROM sqlite_master WHERE name='promote_admit_receipt'").fetchone()
        if row is None:c.execute(DDL)
        elif tuple(row)!=("table",DDL):raise ValueError("unsupported receipt table")
        prior=c.execute("SELECT * FROM promote_admit_receipt WHERE pin=?",(pin,)).fetchone()
        if prior is None:
            for t,col,p in (("compat_promotion_receipt","approval_sha256",a["promotion_approval_sha256"]),("submission_receipt","pin",a["new_packet_sha256"])):
                if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",(t,)).fetchone() and c.execute(f"SELECT 1 FROM {t} WHERE {col}=?",(p,)).fetchone():raise ValueError("operation already completed outside this combined review")
        r=gate.apply(c,before,after,policy,plan,promotion,a["promotion_approval_sha256"])
        s=gs.submit(c,packet,a["new_packet_sha256"])
        for x in s["jobs"]:
            if (x["version"],x["model_pin"])!=targets[x["model"]]:raise ValueError("first batch bound to unexpected version")
        out={"schema":"stackweft.promote-admit-result.v1","approval_sha256":pin,"promotion":r,"submission":s,"submission_receipt_sha256":lb.digest(lb.enc(s))}
        b=lb.enc(out)
        if prior is None:c.execute("INSERT INTO promote_admit_receipt VALUES(?,?,?)",(pin,b,lb.digest(b)))
        elif bytes(prior["receipt"])!=b or prior["receipt_sha256"]!=lb.digest(b):raise ValueError("combined receipt mismatch")
        return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path)
    keys=("before","after","policy","plan","promotion","packet","approval")
    for k in keys:p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);z=p.parse_args();c=None
    try:c=lb.open_db(z.workspace);sys.stdout.buffer.write(lb.enc(apply(c,*[lb.bounded(getattr(z,k)) for k in keys],z.pin)))
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
