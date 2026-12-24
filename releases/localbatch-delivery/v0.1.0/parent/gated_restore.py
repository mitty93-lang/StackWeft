"""Restore exactly the two or more versions named by a reviewed native promotion receipt."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_promote as gp
import guarded_rollback as gr
DDL="CREATE TABLE reviewed_restore (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"

def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("approval pin mismatch")
    a=lb.decode(raw);lb.fields(a,("schema","promotion_approval_sha256","promotion_receipt_sha256"))
    if a["schema"]!="stackweft.reviewed-restore.v1":raise ValueError("wrong approval schema")
    ap=lb.pin(a["promotion_approval_sha256"]);rp=lb.pin(a["promotion_receipt_sha256"])
    with lb.tx(c):
        row=c.execute("SELECT * FROM compat_promotion_receipt WHERE approval_sha256=?",(ap,)).fetchone()
        if row is None or row["receipt_sha256"]!=rp or lb.digest(bytes(row["receipt"]))!=rp:raise ValueError("promotion receipt mismatch")
        p=lb.decode(bytes(row["receipt"]));lb.fields(p,("schema","approval_sha256","policy_sha256","compatibility_sha256","promotion"))
        if p["schema"]!="stackweft.gated-promotion-result.v1" or p["approval_sha256"]!=ap:raise ValueError("wrong promotion receipt")
        pp=lb.pin(p["promotion"]["plan_sha256"])
        pr=c.execute("SELECT * FROM promotion_receipt WHERE pin=?",(pp,)).fetchone()
        if pr is None or lb.digest(bytes(pr["plan"]))!=pp:raise ValueError("missing reviewed plan")
        plan=lb.decode(bytes(pr["plan"]))
        if gp.checked(c,pr,bytes(pr["plan"]),pp,plan)!=p["promotion"]:raise ValueError("promotion event mismatch")
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='reviewed_restore'").fetchone()
        if t is None:c.execute(DDL)
        elif tuple(t)!=("table",DDL):raise ValueError("unsupported receipt table")
        prior=c.execute("SELECT * FROM reviewed_restore WHERE pin=?",(pin,)).fetchone()
        if prior:
            b=bytes(prior["receipt"])
            if lb.digest(b)!=prior["receipt_sha256"]:raise ValueError("restore receipt integrity")
            r=lb.decode(b);lb.fields(r,("schema","approval_sha256","promotion_receipt_sha256","models"))
            if r["schema"]!="stackweft.reviewed-restore-result.v1" or r["approval_sha256"]!=pin or r["promotion_receipt_sha256"]!=rp or len(r["models"])!=len(p["promotion"]["models"]):raise ValueError("restore receipt binding")
            for x,y in zip(p["promotion"]["models"],r["models"]):
                lb.fields(y,("name","version","previous","switch_event"))
                if (x["name"],x["previous"],x["version"])!=(y["name"],y["version"],y["previous"]) or y["switch_event"]<=x["switch_event"]:raise ValueError("restore member mismatch")
                e=c.execute("SELECT verb,name,version,other FROM event WHERE event_id=?",(y["switch_event"],)).fetchone()
                if e is None or tuple(e)!=("rollback",y["name"],y["version"],y["previous"]):raise ValueError("restore event mismatch")
            return r
        for x,y in zip(p["promotion"]["models"],plan["models"]):
            q=gr.plan(c,x["name"])
            if (q["active"],q["previous"],q["switch_event"],q["active_pin"],q["previous_pin"])!=(x["version"],x["previous"],x["switch_event"],y["target_pin"],y["active_pin"]):raise ValueError("promotion superseded or version changed")
        out=[]
        for x in p["promotion"]["models"]:
            n,v,old=x["name"],x["previous"],x["version"]
            c.execute("UPDATE active SET version=?,previous=? WHERE name=?",(v,old,n))
            out.append({"name":n,"version":v,"previous":old,"switch_event":lb.event(c,"rollback",n,v,old)})
        r={"schema":"stackweft.reviewed-restore-result.v1","approval_sha256":pin,"promotion_receipt_sha256":rp,"models":out};b=lb.enc(r)
        c.execute("INSERT INTO reviewed_restore VALUES(?,?,?)",(pin,b,lb.digest(b)));return r

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("approval",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:
        c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(apply(c,lb.bounded(a.approval),a.pin)));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
