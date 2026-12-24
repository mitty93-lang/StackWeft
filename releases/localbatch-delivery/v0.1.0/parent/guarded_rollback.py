"""Atomic rollback bound to a previously inspected model switch."""
import argparse, sqlite3, sys, zipfile
from pathlib import Path
import localbatch as lb

def plan(c,name):
    n=lb.nz(name)
    old=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
    if old is None or old["previous"] is None: raise ValueError("no previous version")
    a,b=old["version"],old["previous"]
    ev=c.execute("SELECT event_id,version,other FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(n,)).fetchone()
    if ev is None or ev["version"]!=a or ev["other"]!=b: raise ValueError("active history mismatch")
    ar,br=lb.lookup(c,n,a),lb.lookup(c,n,b)
    lb.stored(ar);lb.stored(br)
    return {"schema":"stackweft.guarded-rollback.v1","name":n,"active":a,"previous":b,"active_pin":ar["pin"],"previous_pin":br["pin"],"switch_event":ev["event_id"]}

def inspect(c,name):
    with lb.tx(c): return plan(c,name)

def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("plan pin mismatch")
    p=lb.decode(raw);lb.fields(p,("schema","name","active","previous","active_pin","previous_pin","switch_event"))
    if p["schema"]!="stackweft.guarded-rollback.v1" or type(p["switch_event"])is not int:raise ValueError("invalid plan")
    with lb.tx(c):
        if plan(c,p["name"])!=p:raise ValueError("stale rollback plan")
        n,a,b=p["name"],p["active"],p["previous"]
        c.execute("UPDATE active SET version=?,previous=? WHERE name=?",(b,a,n))
        e=lb.event(c,"rollback",n,b,a)
    return {"schema":"stackweft.guarded-rollback-result.v1","name":n,"version":b,"previous":a,"event":e,"plan_sha256":pin}

def main():
    q=argparse.ArgumentParser(description=__doc__);q.add_argument("workspace",type=Path);s=q.add_subparsers(dest="mode",required=True)
    i=s.add_parser("inspect");i.add_argument("name")
    a=s.add_parser("apply");a.add_argument("plan",type=Path);a.add_argument("--pin",required=True)
    z=q.parse_args();c=None
    try:
        c=lb.open_db(z.workspace)
        r=inspect(c,z.name) if z.mode=="inspect" else apply(c,lb.bounded(z.plan),z.pin)
        sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:
        print(str(e),file=sys.stderr);return 2
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
