"""Recover a committed group rollback receipt after a lost response."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
from group_rollback import inspect,names
from guarded_rollback import plan
DDL="CREATE TABLE group_receipt (pin TEXT PRIMARY KEY, plan BLOB NOT NULL, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def checked(c,row,raw,pin,p):
    if bytes(row["plan"])!=raw or lb.digest(bytes(row["receipt"]))!=row["receipt_sha256"]:raise ValueError("receipt integrity mismatch")
    result=lb.decode(bytes(row["receipt"]))
    lb.fields(result,("schema","plan_sha256","models"))
    if result["schema"]!="stackweft.group-rollback-durable.v1" or result["plan_sha256"]!=pin or len(result["models"])!=len(p["models"]):raise ValueError("receipt binding mismatch")
    for a,b in zip(p["models"],result["models"]):
        lb.fields(b,("name","version","previous","switch_event"))
        if a["name"]!=b["name"] or a["previous"]!=b["version"] or a["active"]!=b["previous"]:raise ValueError("receipt member mismatch")
        ev=c.execute("SELECT verb,name,version,other FROM event WHERE event_id=?",(b["switch_event"],)).fetchone()
        if ev is None or tuple(ev)!=("rollback",b["name"],b["version"],b["previous"]):raise ValueError("receipt event mismatch")
        if b["switch_event"]<=a["switch_event"]:raise ValueError("receipt event order")
    return result

def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("group pin mismatch")
    p=lb.decode(raw);lb.fields(p,("schema","models"))
    if p["schema"]!="stackweft.group-rollback.v1" or type(p["models"])is not list:raise ValueError("invalid group plan")
    a=names([x["name"] for x in p["models"]])
    with lb.tx(c):
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='group_receipt'").fetchone()
        if table is None:c.execute(DDL)
        elif tuple(table)!=("table",DDL):raise ValueError("unsupported receipt table")
        row=c.execute("SELECT * FROM group_receipt WHERE pin=?",(pin,)).fetchone()
        if row is not None:return checked(c,row,raw,pin,p)
        current=[plan(c,n) for n in a]
        if current!=p["models"]:raise ValueError("stale or changed group plan")
        results=[]
        for v in current:
            n,old,b=v["name"],v["active"],v["previous"]
            c.execute("UPDATE active SET version=?,previous=? WHERE name=?",(b,old,n))
            results.append({"name":n,"version":b,"previous":old,"switch_event":lb.event(c,"rollback",n,b,old)})
        r={"schema":"stackweft.group-rollback-durable.v1","plan_sha256":pin,"models":results};data=lb.enc(r)
        c.execute("INSERT INTO group_receipt(pin,plan,receipt,receipt_sha256) VALUES(?,?,?,?)",(pin,raw,data,lb.digest(data)))
        return checked(c,c.execute("SELECT * FROM group_receipt WHERE pin=?",(pin,)).fetchone(),raw,pin,p)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);s=p.add_subparsers(dest="mode",required=True)
    a=s.add_parser("inspect");a.add_argument("model",nargs="+")
    a=s.add_parser("apply");a.add_argument("plan",type=Path);a.add_argument("--pin",required=True)
    z=p.parse_args();c=None
    try:
        c=lb.open_db(z.workspace);r=inspect(c,z.model) if z.mode=="inspect" else apply(c,lb.bounded(z.plan),z.pin)
        sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
