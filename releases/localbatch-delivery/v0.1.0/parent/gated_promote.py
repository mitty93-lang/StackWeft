"""Atomic local promotion bound to a fresh reviewed native compatibility result."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
from contextlib import nullcontext
import localbatch as lb
import group_promote as gp
import group_compat as gc
import group_submit as gs
DDL="CREATE TABLE compat_promotion_receipt (approval_sha256 TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"

def apply(c,a,b,policy,plan,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approved authorization mismatch")
    au=lb.decode(approval);lb.fields(au,("schema","policy_sha256","compatibility_sha256","promotion_plan_sha256"))
    if au["schema"]!="stackweft.gated-promotion.v1" or lb.digest(policy)!=lb.pin(au["policy_sha256"]) or lb.digest(plan)!=lb.pin(au["promotion_plan_sha256"]):raise ValueError("approval bind mismatch")
    lb.pin(au["compatibility_sha256"])
    with (nullcontext() if c.in_transaction else lb.tx(c)):
        # Both native groups replay inside this same transaction. No competing writer
        # can change current state between checked result and conditional promotion.
        r=gc.evaluate(c,a,b,policy,au["policy_sha256"])
        if r["status"]!="pass" or lb.digest(lb.enc(r))!=au["compatibility_sha256"]:raise ValueError("compatibility evidence held or changed")
        pol=lb.decode(policy);p=lb.decode(plan);lb.fields(p,("schema","models"))
        if p["schema"]!="stackweft.group-promotion.v1":raise ValueError("invalid promotion plan")
        groups=[]
        for raw,k in ((a,"before"),(b,"after")):
            pin2=pol[k]["packet_sha256"]
            row=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pin2,)).fetchone()
            if row is None:raise ValueError("missing submission")
            g=gs.checked(c,row,pin2,gs.parse(raw));m={}
            for x in g["jobs"]:
                val=(x["version"],x["model_pin"])
                if x["model"] in m and m[x["model"]]!=val:raise ValueError("mixed model versions within group")
                m[x["model"]]=val
            groups.append(m)
        before,after=groups
        if set(before)!=set(after) or set(before)!={x["name"] for x in p["models"]}:raise ValueError("plan and tested scope mismatch")
        for x in p["models"]:
            n=x["name"]
            if (x["active"],x["active_pin"])!=before[n] or (x["target"],x["target_pin"])!=after[n]:raise ValueError("plan versions differ from tested versions")
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='compat_promotion_receipt'").fetchone()
        if t is None:c.execute(DDL)
        elif tuple(t)!=("table",DDL):raise ValueError("unsupported receipt table")
        prior=c.execute("SELECT * FROM compat_promotion_receipt WHERE approval_sha256=?",(pin,)).fetchone()
        if prior is None:
            t=c.execute("SELECT type FROM sqlite_master WHERE name='promotion_receipt'").fetchone()
            if t is not None and c.execute("SELECT 1 FROM promotion_receipt WHERE pin=?",(au["promotion_plan_sha256"],)).fetchone():raise ValueError("promotion already performed outside this approval")
        result=gp.apply(c,plan,au["promotion_plan_sha256"])
        full={"schema":"stackweft.gated-promotion-result.v1","approval_sha256":pin,"policy_sha256":au["policy_sha256"],"compatibility_sha256":au["compatibility_sha256"],"promotion":result}
        raw=lb.enc(full)
        if prior is not None:
            if bytes(prior["receipt"])!=raw or prior["receipt_sha256"]!=lb.digest(raw):raise ValueError("historical approval receipt mismatch")
        else:c.execute("INSERT INTO compat_promotion_receipt VALUES(?,?,?)",(pin,raw,lb.digest(raw)))
        return full
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path)
    for k in ("before","after","policy","plan","approval"):p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);z=p.parse_args();c=None
    try:
      c=lb.open_db(z.workspace);r=apply(c,*[lb.bounded(getattr(z,k)) for k in ("before","after","policy","plan","approval")],z.pin);sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
      if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
