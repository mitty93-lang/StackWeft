"""Review and atomically promote multiple registered LocalBatch model versions."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
from contextlib import nullcontext
import localbatch as lb
from group_rollback import names
DDL="CREATE TABLE promotion_receipt (pin TEXT PRIMARY KEY, plan BLOB NOT NULL, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def pairs(items):
    if type(items)is not list:raise ValueError("invalid targets")
    for v in items:lb.fields(v,("name","target"))
    order=names([v["name"] for v in items]);mapping={v["name"]:lb.nz(v["target"]) for v in items}
    return [(n,mapping[n]) for n in order]
def inspect_member(c,n,v):
    old=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
    if old is None or old["version"]==v:raise ValueError("distinct active and target versions required")
    ev=c.execute("SELECT event_id,version,other FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(n,)).fetchone()
    if ev is None or (ev["version"],ev["other"])!=tuple(old):raise ValueError("active history mismatch")
    a,b=lb.lookup(c,n,old["version"]),lb.lookup(c,n,v);lb.stored(a);lb.stored(b)
    if a["adapter"]!=b["adapter"]:raise ValueError("adapter mismatch")
    return {"name":n,"active":old["version"],"target":v,"active_pin":a["pin"],"target_pin":b["pin"],"switch_event":ev["event_id"]}
def inspect(c,items):
    with lb.tx(c):return {"schema":"stackweft.group-promotion.v1","models":[inspect_member(c,n,v) for n,v in pairs(items)]}
def checked(c,row,raw,pin,p):
    if bytes(row["plan"])!=raw or lb.digest(bytes(row["receipt"]))!=row["receipt_sha256"]:raise ValueError("receipt integrity mismatch")
    r=lb.decode(bytes(row["receipt"]));lb.fields(r,("schema","plan_sha256","models"))
    if r["schema"]!="stackweft.group-promotion-result.v1" or r["plan_sha256"]!=pin or len(r["models"])!=len(p["models"]):raise ValueError("receipt binding mismatch")
    for a,b in zip(p["models"],r["models"]):
        lb.fields(b,("name","version","previous","switch_event"))
        if (b["name"],b["version"],b["previous"])!=(a["name"],a["target"],a["active"]) or b["switch_event"]<=a["switch_event"]:raise ValueError("receipt member mismatch")
        e=c.execute("SELECT verb,name,version,other FROM event WHERE event_id=?",(b["switch_event"],)).fetchone()
        if e is None or tuple(e)!=("promote",b["name"],b["version"],b["previous"]):raise ValueError("receipt event mismatch")
    return r
def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("plan pin mismatch")
    p=lb.decode(raw);lb.fields(p,("schema","models"))
    if p["schema"]!="stackweft.group-promotion.v1" or type(p["models"])is not list:raise ValueError("invalid plan")
    for a in p["models"]:lb.fields(a,("name","active","target","active_pin","target_pin","switch_event"))
    seq=pairs([{"name":a["name"],"target":a["target"]} for a in p["models"]])
    if seq!=[(a["name"],a["target"]) for a in p["models"]]:raise ValueError("noncanonical plan")
    with (nullcontext() if c.in_transaction else lb.tx(c)):
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='promotion_receipt'").fetchone()
        if table is None:c.execute(DDL)
        elif tuple(table)!=("table",DDL):raise ValueError("unsupported receipt table")
        row=c.execute("SELECT * FROM promotion_receipt WHERE pin=?",(pin,)).fetchone()
        if row is not None:return checked(c,row,raw,pin,p)
        current=[inspect_member(c,n,v) for n,v in seq]
        if current!=p["models"]:raise ValueError("stale or changed promotion plan")
        result=[]
        for a in current:
            n,v,old=a["name"],a["target"],a["active"]
            c.execute("UPDATE active SET version=?,previous=? WHERE name=?",(v,old,n))
            result.append({"name":n,"version":v,"previous":old,"switch_event":lb.event(c,"promote",n,v,old)})
        r={"schema":"stackweft.group-promotion-result.v1","plan_sha256":pin,"models":result};b=lb.enc(r)
        c.execute("INSERT INTO promotion_receipt VALUES(?,?,?,?)",(pin,raw,b,lb.digest(b)))
        return checked(c,c.execute("SELECT * FROM promotion_receipt WHERE pin=?",(pin,)).fetchone(),raw,pin,p)
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("workspace",type=Path);s=ap.add_subparsers(dest="mode",required=True)
    i=s.add_parser("inspect");i.add_argument("targets",type=Path)
    a=s.add_parser("apply");a.add_argument("plan",type=Path);a.add_argument("--pin",required=True)
    z=ap.parse_args();c=None
    try:
        c=lb.open_db(z.workspace)
        r=inspect(c,lb.decode(lb.bounded(z.targets))) if z.mode=="inspect" else apply(c,lb.bounded(z.plan),z.pin)
        sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:ap.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
