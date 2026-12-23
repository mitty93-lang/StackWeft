"""Build a single immutable draft deployment review from a native shadow evaluation."""
import argparse,io,os,sqlite3,sys,tempfile,zipfile
from pathlib import Path
import localbatch as lb
import group_export as ge
import group_promote as gp
import shadow_compare as sc
def prepare(c,packet,policy,pin,out):
    if out.exists() or out.is_symlink():raise ValueError("new output required")
    if lb.digest(policy)!=lb.pin(pin):raise ValueError("policy pin mismatch")
    c.execute("BEGIN")
    try:
        r=sc.evaluate(c,packet,policy,pin);p=lb.decode(policy)
        plan={"schema":"stackweft.group-promotion.v1","models":[gp.inspect_member(c,n,v) for n,v in gp.pairs([{"name":n,"target":t["version"]} for n,t in p["candidates"].items()])]}
        for m in plan["models"]:
            if m["target_pin"]!=p["candidates"][m["name"]]["model_pin"]:raise ValueError("candidate changed")
        # This is not an approval document; the reviewer must construct and
        # independently authorize the exact approval for the existing promotion CLI.
        report={"schema":"stackweft.shadow-review.v1","status":"ready_for_review" if r["status"]=="pass" else "held",
                "policy_sha256":pin,"shadow_sha256":lb.digest(lb.enc(r)),"plan_sha256":lb.digest(lb.enc(plan)),"rows":r["rows"],"approval_required":True}
        files={"shadow-policy.json":policy,"shadow-result.json":lb.enc(r),"promotion-plan.json":lb.enc(plan),"review.json":lb.enc(report)}
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,"w") as z:
            for k,v in sorted(files.items()):
                i=zipfile.ZipInfo(k,(2026,12,23,0,0,0));i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED)
        data=buf.getvalue()
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sorted(z.namelist())!=sorted(files) or any(z.read(k)!=v for k,v in files.items()):raise ValueError("draft readback mismatch")
        fd,tmp=tempfile.mkstemp(prefix=".shadow-review-",dir=out.parent)
        try:
            with os.fdopen(fd,"wb") as h:h.write(data);h.flush();os.fsync(h.fileno())
            if lb.bounded(Path(tmp),8*lb.LIMIT)!=data:raise ValueError("draft staging mismatch")
            os.link(tmp,out)
        finally:os.unlink(tmp)
        return {**report,"draft_bundle_sha256":lb.digest(data)}
    finally:c.rollback()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path);p.add_argument("policy",type=Path);p.add_argument("output",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:c=ge.open_read(a.workspace);r=prepare(c,lb.bounded(a.packet),lb.bounded(a.policy),a.pin,a.output);sys.stdout.buffer.write(lb.enc(r));return 0 if r["status"]=="ready_for_review" else 1
    except (OSError,ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
