"""Atomically readmit a pinned queued native group to explicitly reviewed active versions."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_submit as gs
DDL="CREATE TABLE readmission_receipt (pin TEXT PRIMARY KEY, receipt BLOB NOT NULL, receipt_sha256 TEXT NOT NULL)"
def readmit(c,source,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval digest mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","source_packet_sha256","source_receipt_sha256","targets"))
    if a["schema"]!="stackweft.readmit.v1" or lb.digest(source)!=lb.pin(a["source_packet_sha256"]):raise ValueError("source packet mismatch")
    items=gs.parse(source);targets=a["targets"]
    if type(targets)is not list or len(targets)!=len(items):raise ValueError("target count")
    for t in targets:lb.fields(t,("old_job","new_job","version","model_pin","switch_event"));lb.nz(t["new_job"]);lb.nz(t["version"]);lb.pin(t["model_pin"])
    if len({t["new_job"] for t in targets})!=len(targets) or set(t["new_job"] for t in targets)&set(i[0] for i in items):raise ValueError("distinct new job IDs required")
    with lb.tx(c):
        row=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(a["source_packet_sha256"],)).fetchone()
        if row is None or row["receipt_sha256"]!=lb.pin(a["source_receipt_sha256"]):raise ValueError("source receipt mismatch")
        original=gs.checked(c,row,a["source_packet_sha256"],items)
        packet=lb.enc({"schema":"stackweft.group-submit.v1","jobs":[{"job":t["new_job"],"model":i[1],"input":i[4]} for i,t in zip(items,targets)]});pp=lb.digest(packet)
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='readmission_receipt'").fetchone()
        if table is None:c.execute(DDL)
        elif tuple(table)!=("table",DDL):raise ValueError("receipt table mismatch")
        existing=c.execute("SELECT * FROM readmission_receipt WHERE pin=?",(pin,)).fetchone()
        for i,t,o in zip(items,targets,original["jobs"]):
            if t["old_job"]!=i[0]:raise ValueError("source mapping mismatch")
            if existing is None:
                q=lb.jo(c,i[0])
                if q["status"]!="queued":raise ValueError("source job no longer queued")
                ev=c.execute("SELECT event_id,version FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(i[1],)).fetchone()
                active=c.execute("SELECT version FROM active WHERE name=?",(i[1],)).fetchone()
                if ev is None or tuple(ev)!=(t["switch_event"],t["version"]) or active is None or active[0]!=t["version"]:raise ValueError("active version changed")
                m=lb.lookup(c,i[1],t["version"]);lb.stored(m)
                if m["pin"]!=t["model_pin"] or t["version"]==o["version"]:raise ValueError("reviewed target differs or no version change")
        if existing is None and c.execute("SELECT 1 FROM submission_receipt WHERE pin=?",(pp,)).fetchone():raise ValueError("already admitted outside approval")
        r=gs.submit(c,packet,pp)
        for t,j in zip(targets,r["jobs"]):
            if (t["new_job"],t["version"],t["model_pin"])!=(j["job"],j["version"],j["model_pin"]):raise ValueError("new job pin mismatch")
        result={"schema":"stackweft.readmit-result.v1","approval_sha256":pin,"new_packet":lb.decode(packet),"new_packet_sha256":pp,"new_submission_receipt_sha256":lb.digest(lb.enc(r)),"old_jobs":[x[0] for x in items]}
        raw=lb.enc(result)
        if existing is None:c.execute("INSERT INTO readmission_receipt VALUES(?,?,?)",(pin,raw,lb.digest(raw)))
        elif bytes(existing["receipt"])!=raw or existing["receipt_sha256"]!=lb.digest(raw):raise ValueError("readmission receipt mismatch")
        return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("source",type=Path);p.add_argument("approval",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(readmit(c,lb.bounded(a.source),lb.bounded(a.approval),a.pin)))
    except (OSError,ValueError,TypeError,KeyError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
