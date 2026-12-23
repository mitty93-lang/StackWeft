"""Read a pinned LocalBatch rollback receipt and distinguish current from historical state."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
from group_receipt import checked,DDL
from group_rollback import names

def status(db,dbpin,pin):
    lb.pin(dbpin);lb.pin(pin)
    if db.is_symlink() or not db.is_file() or db.stat().st_size>150_000_000:raise ValueError("bounded regular database required")
    def settled():return not any(Path(str(db)+s).exists() for s in ("-wal","-shm","-journal"))
    if not settled():raise ValueError("settled snapshot required")
    raw=db.read_bytes()
    if lb.digest(raw)!=dbpin:raise ValueError("snapshot pin mismatch")
    c=sqlite3.connect(":memory:")
    try:
        c.deserialize(raw);c.row_factory=sqlite3.Row
        c.execute("PRAGMA trusted_schema=OFF");c.execute("PRAGMA query_only=ON")
        if c.execute("PRAGMA user_version").fetchone()[0]!=1:raise ValueError("unsupported workspace")
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='group_receipt'").fetchone()
        if table is None or tuple(table)!=("table",DDL):raise ValueError("missing or unsupported receipt table")
        row=c.execute("SELECT * FROM group_receipt WHERE pin=?",(pin,)).fetchone()
        if row is None:raise ValueError("receipt not found")
        pb=bytes(row["plan"])
        if lb.digest(pb)!=pin:raise ValueError("stored plan pin mismatch")
        p=lb.decode(pb);lb.fields(p,("schema","models"))
        if p["schema"]!="stackweft.group-rollback.v1" or type(p["models"])is not list:raise ValueError("bad plan shape")
        if names([v["name"] for v in p["models"]])!=[v["name"] for v in p["models"]]:raise ValueError("noncanonical members")
        r=checked(c,row,pb,pin,p);out=[]
        for plan,hist in zip(p["models"],r["models"]):
            lb.fields(plan,("schema","name","active","previous","active_pin","previous_pin","switch_event"))
            n=hist["name"]
            for k,v in (("active","active_pin"),("previous","previous_pin")):
                m=lb.lookup(c,n,plan[k])
                if m["pin"]!=plan[v]:raise ValueError("historical model pin mismatch")
                mf=lb.manifest(bytes(m["manifest"]),m["pin"])
                lb.verify_contents(mf,lb.zip_read(bytes(m["contents"]),mf))
            active=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
            latest=c.execute("SELECT event_id,version,other FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(n,)).fetchone()
            if active is None or latest is None or tuple(active)!=(latest["version"],latest["other"]) or latest["event_id"]<hist["switch_event"]:raise ValueError("current history mismatch")
            m=lb.lookup(c,n,active["version"]);lb.stored(m)
            out.append({"name":n,"receipt_version":hist["version"],"receipt_switch":hist["switch_event"],"current_version":active["version"],"current_switch":latest["event_id"],"status":"current" if latest["event_id"]==hist["switch_event"] else "superseded","same_version":active["version"]==hist["version"]})
    finally:c.close()
    if not settled() or db.read_bytes()!=raw:raise ValueError("snapshot changed during review")
    num=sum(x["status"]=="current" for x in out)
    return {"schema":"stackweft.group-receipt-status.v1","snapshot_sha256":dbpin,"plan_sha256":pin,"status":"current" if num==len(out) else "superseded" if num==0 else "mixed","members":out}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("snapshot",type=Path);p.add_argument("--db-sha256",required=True);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:sys.stdout.buffer.write(lb.enc(status(a.snapshot,a.db_sha256,a.plan_sha256)));return 0
    except (OSError,ValueError,KeyError,TypeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
