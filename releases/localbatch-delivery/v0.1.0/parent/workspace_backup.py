"""Create a consistent local SQLite model-workspace backup and restore a pinned copy."""
import argparse, os, sqlite3, sys, tempfile, time, zipfile
from pathlib import Path
import localbatch as lb
import group_export as ge
import gated_promote, gated_restore, group_promote, group_readmit, group_receipt
import group_retire, group_submit, promote_admit, promote_execute, shadow_promote
MAX=128*1024*1024
DDL={s.split()[2]:s for s in (*lb.DDL,*(m.DDL for m in (gated_promote,gated_restore,group_promote,group_readmit,group_receipt,group_retire,group_submit,promote_admit,promote_execute,shadow_promote)))}
def verify(c):
    if c.execute("PRAGMA user_version").fetchone()[0]!=1:raise ValueError("unsupported workspace")
    if c.execute("PRAGMA page_count").fetchone()[0]*c.execute("PRAGMA page_size").fetchone()[0]>MAX:raise ValueError("workspace too large")
    s={r[0]:r[1] for r in c.execute("SELECT name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    if not {"model","active","event","job"}<=s.keys() or any(DDL.get(n)!=sql for n,sql in s.items()):raise ValueError("unexpected workspace schema")
    if [r[0] for r in c.execute("PRAGMA integrity_check")]!=["ok"] or c.execute("PRAGMA foreign_key_check").fetchone():raise ValueError("workspace integrity check failed")
    adapters={}; counts={"models":0,"queued":0,"complete":0,"queued_rows":0,"completed_rows":0,"receipts":0}
    for m in c.execute("SELECT * FROM model"):
        mf=lb.manifest(bytes(m["manifest"]),m["pin"])
        if mf["adapter"]!=m["adapter"]:raise ValueError("model adapter mismatch")
        adapters[(m["name"],m["version"])]=(m,mf,lb.make_adapter(mf,lb.zip_read(bytes(m["contents"]),mf)))
        counts["models"]+=1
    for a in c.execute("SELECT * FROM active"):
        if adapters[(a["name"],a["version"])][0]["revoked"]:raise ValueError("active model revoked")
    for j in c.execute("SELECT * FROM job"):
        m,mf,a=adapters[(j["name"],j["version"])]
        lb.pin(j["fingerprint"])
        if j["status"]=="queued":
            b=bytes(j["body"])
            if lb.digest(b)!=j["fingerprint"] or len(a.inputs(lb.decode(b)))!=j["row_count"]:raise ValueError("queued input mismatch")
            counts["queued"]+=1;counts["queued_rows"]+=j["row_count"]
        else:
            r=lb.result(c,j["id"]);out=r["result"]
            expected={"job":j["id"],"model":j["name"],"version":j["version"],"input_sha256":j["fingerprint"],"result_sha256":lb.digest(bytes(j["result"])),"model_manifest_sha256":m["pin"],"data_source_sha256":mf["provenance_sha256"],"rows":j["row_count"],"adapter":mf["adapter"],"status":"complete"}
            if r["receipt"]!=expected or len(out.get("predictions",out.get("rows",[])))!=j["row_count"]:raise ValueError("result receipt mismatch")
            counts["complete"]+=1;counts["completed_rows"]+=j["row_count"]
    for name in sorted(s.keys()-{"model","active","event","job"}):
        for row in c.execute("SELECT receipt,receipt_sha256 FROM "+name):
            if lb.digest(bytes(row[0]))!=row[1]:raise ValueError("transaction receipt mismatch")
            lb.decode(bytes(row[0]));counts["receipts"]+=1
    return counts
def checked(path):
    c=ge.open_read(path)
    try:return verify(c)
    finally:c.close()
def output(path,raw):
    # Atomic no-overwrite install on same filesystem. Never overwrite live databases.
    if path.exists() or path.is_symlink():raise ValueError("destination must be new")
    with tempfile.TemporaryDirectory(dir=path.parent) as td:
        p=Path(td)/"copy.sqlite"
        with p.open("xb") as f:
            f.write(raw);f.flush();os.fsync(f.fileno())
        counts=checked(p)
        if any(Path(str(path)+s).exists() for s in ("-wal","-shm","-journal")):raise ValueError("destination sidecars exist")
        os.link(p,path)
    return {"sha256":lb.digest(raw),"bytes":len(raw),**counts}
def backup(source,destination):
    c=ge.open_read(source)
    try:
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"snapshot.sqlite"
            d=sqlite3.connect(p,timeout=5);deadline=time.monotonic()+15; page_size=c.execute("PRAGMA page_size").fetchone()[0]
            def progress(status,remaining,total):
                if time.monotonic()>deadline:raise ValueError("backup deadline exceeded")
                if total*page_size>MAX:raise ValueError("workspace too large")
            # Read snapshot, including committed WAL pages, using SQLite's backup API.
            try:c.backup(d,pages=64,progress=progress,sleep=.03)
            finally:d.close()
            b=lb.bounded(p,MAX)
        return output(destination,b)
    finally:c.close()
def restore(source,destination,pin):
    b=lb.bounded(source,MAX)
    if lb.digest(b)!=lb.pin(pin):raise ValueError("backup pin mismatch")
    return output(destination,b)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("action",choices=["backup","restore"]);p.add_argument("source",type=Path);p.add_argument("destination",type=Path);p.add_argument("--pin");a=p.parse_args()
    try:
        z=backup(a.source,a.destination) if a.action=="backup" and a.pin is None else restore(a.source,a.destination,a.pin) if a.action=="restore" else (_ for _ in ()).throw(ValueError("backup takes no pin"))
        sys.stdout.buffer.write(lb.enc(z))
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
