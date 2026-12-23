"""Atomic reviewed rollback of a group of dependent local model versions."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
from guarded_rollback import plan

def names(x):
    if type(x)is not list or not 2<=len(x)<=32:raise ValueError("two to 32 distinct model names required")
    a=sorted(map(lb.nz,x))
    if len(set(a))!=len(a):raise ValueError("duplicate model")
    return a
def inspect(c,models):
    a=names(models)
    with lb.tx(c):return {"schema":"stackweft.group-rollback.v1","models":[plan(c,n) for n in a]}

def apply(c,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("group pin mismatch")
    p=lb.decode(raw);lb.fields(p,("schema","models"))
    if p["schema"]!="stackweft.group-rollback.v1" or type(p["models"])is not list:raise ValueError("invalid group plan")
    a=names([x["name"] for x in p["models"]])
    with lb.tx(c):
        current=[plan(c,n) for n in a]
        if current!=p["models"]:raise ValueError("stale or changed group plan")
        results=[]
        for v in current:
            n,prior,b=v["name"],v["active"],v["previous"]
            c.execute("UPDATE active SET version=?,previous=? WHERE name=?",(b,prior,n))
            event_id=lb.event(c,"rollback",n,b,prior)
            results.append({"name":n,"version":b,"previous":prior,"switch_event":event_id})
    return {"schema":"stackweft.group-rollback-result.v1","plan_sha256":pin,"models":results}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("workspace",type=Path);s=ap.add_subparsers(dest="mode",required=True)
    p=s.add_parser("inspect");p.add_argument("model",nargs="+")
    p=s.add_parser("apply");p.add_argument("plan",type=Path);p.add_argument("--pin",required=True)
    a=ap.parse_args();c=None
    try:
        c=lb.open_db(a.workspace)
        r=inspect(c,a.model) if a.mode=="inspect" else apply(c,lb.bounded(a.plan),a.pin)
        sys.stdout.buffer.write(lb.enc(r));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:ap.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
