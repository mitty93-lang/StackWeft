"""Verify a restored native batch group against its pre-promotion outputs."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_export as ge
from gated_restore import DDL
def verify(c,before,after,approval,pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval pin mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","restore_approval_sha256","restore_receipt_sha256","before","after"))
    if a["schema"]!="stackweft.restore-assurance.v1":raise ValueError("wrong schema")
    c.execute("BEGIN")
    try:
        t=c.execute("SELECT type,sql FROM sqlite_master WHERE name='reviewed_restore'").fetchone()
        if t is None or tuple(t)!=("table",DDL):raise ValueError("missing restore receipt")
        row=c.execute("SELECT * FROM reviewed_restore WHERE pin=?",(lb.pin(a["restore_approval_sha256"]),)).fetchone()
        if row is None or row["receipt_sha256"]!=lb.pin(a["restore_receipt_sha256"]) or lb.digest(bytes(row["receipt"]))!=row["receipt_sha256"]:raise ValueError("restore receipt mismatch")
        r=lb.decode(bytes(row["receipt"]));lb.fields(r,("schema","approval_sha256","promotion_receipt_sha256","models"))
        if r["schema"]!="stackweft.reviewed-restore-result.v1" or r["approval_sha256"]!=a["restore_approval_sha256"]:raise ValueError("wrong receipt")
        models={}
        for x in r["models"]:
            lb.fields(x,("name","version","previous","switch_event"));n=x["name"]
            if n in models:raise ValueError("duplicate model")
            latest=c.execute("SELECT event_id,verb,version,other FROM event WHERE name=? AND verb IN ('promote','rollback') ORDER BY event_id DESC LIMIT 1",(n,)).fetchone()
            if latest is None or tuple(latest)!=(x["switch_event"],"rollback",x["version"],x["previous"]):raise ValueError("restore no longer current")
            active=c.execute("SELECT version,previous FROM active WHERE name=?",(n,)).fetchone()
            if active is None or tuple(active)!=(x["version"],x["previous"]):raise ValueError("active versions changed")
            models[n]=x
        groups=[]
        for k,raw in (("before",before),("after",after)):
            v=a[k];lb.fields(v,("packet_sha256","receipt_sha256"));groups.append(lb.decode(ge.export(c,raw,v["packet_sha256"],v["receipt_sha256"])))
        x,y=groups
        if len(x["jobs"])!=len(y["jobs"]):raise ValueError("group size mismatch")
        seen=set();out=[]
        for f,g in zip(x["jobs"],y["jobs"]):
            u,v=f["receipt"],g["receipt"];n=u["model"]
            if n not in models or u["job"]==v["job"] or u["version"]!=models[n]["version"]:raise ValueError("restore scope mismatch")
            if any(u[k]!=v[k] for k in ("model","version","input_sha256","result_sha256","model_manifest_sha256","rows","adapter")) or f["result"]!=g["result"]:raise ValueError("restored result differs")
            seen.add(n);out.append({"before_job":u["job"],"after_job":v["job"],"rows":u["rows"],"result_sha256":u["result_sha256"]})
        if seen!=set(models):raise ValueError("incomplete restore group")
        return {"schema":"stackweft.restore-assurance-result.v1","approval_sha256":pin,"row_count":sum(i["rows"] for i in out),"jobs":out}
    finally:c.rollback()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path)
    for k in ("before","after","approval"):p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:
      c=ge.open_read(a.workspace);sys.stdout.buffer.write(lb.enc(verify(c,*[lb.bounded(getattr(a,k)) for k in ("before","after","approval")],a.pin)));return 0
    except (ValueError,OSError,TypeError,KeyError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
      if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
