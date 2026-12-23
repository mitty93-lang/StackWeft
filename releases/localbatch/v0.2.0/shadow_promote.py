"""Apply an independently reviewed inactive-candidate shadow result and exact promotion plan atomically."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import shadow_compare as sc
import group_promote as gp
DDL="CREATE TABLE shadow_promotion_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def apply(c,packet,policy,plan,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval digest mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","policy_sha256","shadow_sha256","plan_sha256"))
    if a["schema"]!="stackweft.shadow-promotion.v1" or a["policy_sha256"]!=lb.digest(policy) or a["plan_sha256"]!=lb.digest(plan):raise ValueError("approval binding mismatch")
    lb.pin(a["shadow_sha256"])
    p=lb.decode(policy);pl=lb.decode(plan);lb.fields(pl,("schema","models"))
    if pl["schema"]!="stackweft.group-promotion.v1" or p["baseline_packet_sha256"]!=lb.digest(packet):raise ValueError("plan binding mismatch")
    models={m["name"]:m for m in pl["models"]}
    if len(models)!=len(pl["models"]) or set(models)!=set(p["candidates"]):raise ValueError("scope mismatch")
    for n,m in models.items():
        t=p["candidates"][n]
        if (m["target"],m["target_pin"])!=(t["version"],t["model_pin"]):raise ValueError("reviewed candidate mismatch")
    with lb.tx(c):
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='shadow_promotion_receipt'").fetchone()
        if t is None:c.execute(DDL)
        elif tuple(t)!=("table",DDL):raise ValueError("unsupported receipt store")
        old=c.execute("SELECT * FROM shadow_promotion_receipt WHERE pin=?",(pin,)).fetchone()
        if old is not None:
            rr=bytes(old["receipt"]);r=lb.decode(rr)
            if lb.digest(rr)!=old["receipt_sha256"] or r["approval_sha256"]!=pin or lb.digest(lb.enc(r["shadow"]))!=a["shadow_sha256"]:raise ValueError("historical receipt mismatch")
            q=c.execute("SELECT * FROM promotion_receipt WHERE pin=?",(a["plan_sha256"],)).fetchone()
            if q is None or gp.checked(c,q,plan,a["plan_sha256"],pl)!=r["promotion"]:raise ValueError("historical switch receipt mismatch")
            return r
        if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='promotion_receipt'").fetchone() and c.execute("SELECT 1 FROM promotion_receipt WHERE pin=?",(a["plan_sha256"],)).fetchone():raise ValueError("promotion already applied outside approval")
        r=sc.evaluate(c,packet,policy,a["policy_sha256"])
        if r["status"]!="pass" or lb.digest(lb.enc(r))!=a["shadow_sha256"]:raise ValueError("reviewed shadow evidence held or changed")
        switched=gp.apply(c,plan,a["plan_sha256"])
        out={"schema":"stackweft.shadow-promotion-result.v1","approval_sha256":pin,"shadow":r,"promotion":switched}
        b=lb.enc(out);c.execute("INSERT INTO shadow_promotion_receipt VALUES(?,?,?)",(pin,b,lb.digest(b)));return out
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path)
    keys=("packet","policy","plan","approval")
    for k in keys:p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(apply(c,*[lb.bounded(getattr(a,k)) for k in keys],a.pin)))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
