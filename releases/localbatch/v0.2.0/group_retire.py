"""Atomically retire reviewed inactive model versions while preserving queued and rollback dependencies."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
DDL="CREATE TABLE retirement_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def inspect_member(c,n,v):
    m=lb.lookup(c,n,v)
    if m["revoked"]:raise ValueError("already revoked")
    lb.stored(m)
    a=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
    if a is None or v in tuple(a):raise ValueError("active or rollback dependency")
    ev=c.execute("SELECT event_id,version,other FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(n,)).fetchone()
    if ev is None or tuple(ev)[1:]!=tuple(a):raise ValueError("switch history mismatch")
    jobs=c.execute("SELECT count(*) FROM job WHERE name=? AND version=? AND status='queued'",(n,v)).fetchone()[0]
    if jobs:raise ValueError("queued dependency")
    done=c.execute("SELECT count(*) FROM job WHERE name=? AND version=? AND status='complete'",(n,v)).fetchone()[0]
    return {"name":n,"version":v,"pin":m["pin"],"active":a["version"],"previous":a["previous"],"switch_event":ev["event_id"],"completed_jobs":done}
def inspect(c,targets):
    if type(targets)is not list or not 2<=len(targets)<=32:raise ValueError("two to 32 targets")
    for a in targets:lb.fields(a,("name","version"))
    pairs=sorted((lb.nz(x["name"]),lb.nz(x["version"])) for x in targets)
    if len(set(pairs))!=len(pairs):raise ValueError("duplicate target")
    with lb.tx(c):return {"schema":"stackweft.group-retire.v1","members":[inspect_member(c,n,v) for n,v in pairs]}
def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("review pin mismatch")
    p=lb.decode(raw);lb.fields(p,("schema","members"))
    if p["schema"]!="stackweft.group-retire.v1" or type(p["members"])is not list or not 2<=len(p["members"])<=32:raise ValueError("invalid plan")
    for x in p["members"]:lb.fields(x,("name","version","pin","active","previous","switch_event","completed_jobs"))
    pairs=[(lb.nz(x["name"]),lb.nz(x["version"])) for x in p["members"]]
    if pairs!=sorted(set(pairs)):raise ValueError("noncanonical plan")
    with lb.tx(c):
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='retirement_receipt'").fetchone()
        if t is None:c.execute(DDL)
        elif tuple(t)!=("table",DDL):raise ValueError("receipt schema mismatch")
        prior=c.execute("SELECT * FROM retirement_receipt WHERE pin=?",(pin,)).fetchone()
        if prior:
            b=bytes(prior["receipt"])
            if lb.digest(b)!=prior["receipt_sha256"]:raise ValueError("receipt mismatch")
            r=lb.decode(b);lb.fields(r,("schema","plan_sha256","members"))
            if r["schema"]!="stackweft.group-retire-result.v1" or r["plan_sha256"]!=pin or len(r["members"])!=len(pairs):raise ValueError("receipt binding")
            for x,y in zip(p["members"],r["members"]):
                lb.fields(y,("name","version","pin","revoke_event"))
                m=lb.lookup(c,x["name"],x["version"])
                ev=c.execute("SELECT verb,name,version FROM event WHERE event_id=?",(y["revoke_event"],)).fetchone()
                if (y["name"],y["version"],y["pin"])!=(x["name"],x["version"],x["pin"]) or not m["revoked"] or m["pin"]!=x["pin"] or ev is None or tuple(ev)!=("revoke",x["name"],x["version"]):raise ValueError("retirement event mismatch")
            return r
        if [inspect_member(c,n,v) for n,v in pairs]!=p["members"]:raise ValueError("stale plan")
        out=[]
        for x in p["members"]:
            n,v=x["name"],x["version"]
            c.execute("UPDATE model SET revoked=1 WHERE name=? AND version=?",(n,v));out.append({"name":n,"version":v,"pin":x["pin"],"revoke_event":lb.event(c,"revoke",n,v)})
        r={"schema":"stackweft.group-retire-result.v1","plan_sha256":pin,"members":out};b=lb.enc(r);c.execute("INSERT INTO retirement_receipt VALUES(?,?,?)",(pin,b,lb.digest(b)));return r
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);sp=p.add_subparsers(dest="mode",required=True)
    i=sp.add_parser("inspect");i.add_argument("input",type=Path)
    a=sp.add_parser("apply");a.add_argument("input",type=Path);a.add_argument("--pin",required=True);z=p.parse_args();c=None
    try:
        c=lb.open_db(z.workspace);b=lb.bounded(z.input);r=inspect(c,lb.decode(b)) if z.mode=="inspect" else apply(c,b,z.pin);sys.stdout.buffer.write(lb.enc(r))
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
