"""Read-only independent replay of a previously reviewed native deployment and first batch."""
import argparse,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_export as ge
import group_compat as gc
import group_promote as gp
import group_submit as gs
import gated_promote as gate
import promote_admit as pa
import promote_execute as pe
def record(c,table,ddl,k,pin):
    t=c.execute("SELECT type,sql FROM sqlite_master WHERE name=?",(table,)).fetchone()
    if t is None or tuple(t)!=("table",ddl):raise ValueError("missing or unsupported receipt table")
    # All table and key names are internal constants, never supplied by caller.
    r=c.execute(f"SELECT * FROM {table} WHERE {k}=?",(lb.pin(pin),)).fetchone()
    if r is None or lb.digest(bytes(r["receipt"]))!=r["receipt_sha256"]:raise ValueError("missing or changed receipt")
    return r
def audit(c,before,after,policy,plan,promotion,packet,admission,approval,pin,receipt_pin):
    if lb.digest(approval)!=lb.pin(pin):raise ValueError("approval pin mismatch")
    lb.pin(receipt_pin)
    a=lb.decode(approval);lb.fields(a,("schema","combined_admission_sha256"))
    if a["schema"]!="stackweft.promote-execute.v1" or a["combined_admission_sha256"]!=lb.digest(admission):raise ValueError("execution approval mismatch")
    ad=lb.decode(admission);lb.fields(ad,("schema","promotion_approval_sha256","new_packet_sha256"))
    if ad["schema"]!="stackweft.promote-admit.v1" or ad["promotion_approval_sha256"]!=lb.digest(promotion) or ad["new_packet_sha256"]!=lb.digest(packet):raise ValueError("admission approval mismatch")
    p=lb.decode(promotion);lb.fields(p,("schema","policy_sha256","compatibility_sha256","promotion_plan_sha256"))
    if p["schema"]!="stackweft.gated-promotion.v1" or p["policy_sha256"]!=lb.digest(policy) or p["promotion_plan_sha256"]!=lb.digest(plan):raise ValueError("promotion approval mismatch")
    c.execute("BEGIN")
    try:
        rr=record(c,"promote_execute_receipt",pe.DDL,"pin",pin)
        if rr["receipt_sha256"]!=receipt_pin:raise ValueError("trusted execution receipt digest mismatch")
        r=lb.decode(bytes(rr["receipt"]));lb.fields(r,("schema","approval_sha256","promotion_admission","execution"))
        if r["schema"]!="stackweft.promote-execute-result.v1" or r["approval_sha256"]!=pin:raise ValueError("execution binding mismatch")
        ar=record(c,"promote_admit_receipt",pa.DDL,"pin",a["combined_admission_sha256"]);aa=lb.decode(bytes(ar["receipt"]))
        if aa!=r["promotion_admission"] or aa["approval_sha256"]!=a["combined_admission_sha256"]:raise ValueError("admission receipt mismatch")
        tr=record(c,"compat_promotion_receipt",gate.DDL,"approval_sha256",ad["promotion_approval_sha256"]);t=lb.decode(bytes(tr["receipt"]))
        if t!=aa["promotion"] or t["approval_sha256"]!=ad["promotion_approval_sha256"] or t["policy_sha256"]!=p["policy_sha256"] or t["compatibility_sha256"]!=p["compatibility_sha256"]:raise ValueError("promotion receipt mismatch")
        pp=record(c,"promotion_receipt",gp.DDL,"pin",p["promotion_plan_sha256"])
        models=gp.checked(c,pp,plan,p["promotion_plan_sha256"],lb.decode(plan))
        if models!=t["promotion"]:raise ValueError("historical switch mismatch")
        comp=gc.evaluate(c,before,after,policy,p["policy_sha256"])
        if comp["status"]!="pass" or lb.digest(lb.enc(comp))!=p["compatibility_sha256"]:raise ValueError("compatibility replay mismatch")
        sr=record(c,"submission_receipt",gs.DDL,"pin",ad["new_packet_sha256"])
        if bytes(sr["receipt"])!=lb.enc(aa["submission"]) or sr["receipt_sha256"]!=aa["submission_receipt_sha256"]:raise ValueError("submission receipt mismatch")
        out=lb.decode(ge.export(c,packet,ad["new_packet_sha256"],aa["submission_receipt_sha256"]))
        expected={"schema":"stackweft.group-run.v1","submission_sha256":out["submission_sha256"],"submission_receipt_sha256":out["submission_receipt_sha256"],"job_count":out["job_count"],"rows":out["rows"],"receipts":[x["receipt"] for x in out["jobs"]]}
        if r["execution"]!=expected:raise ValueError("native first-group replay mismatch")
        targets={x["name"]:(x["target"],x["target_pin"]) for x in lb.decode(plan)["models"]}
        if set(targets)!={x["model"] for x in expected["receipts"]} or any(targets[x["model"]]!=(x["version"],x["model_manifest_sha256"]) for x in expected["receipts"]):raise ValueError("first group version mismatch")
        return {"schema":"stackweft.historical-promotion-audit.v1","approval_sha256":pin,"execution_receipt_sha256":receipt_pin,"historical_switch":models,"compatibility":comp,"first_group":expected,"first_group_export_sha256":lb.digest(lb.enc(out)),"scope":"historical local native replay; no current active state or authorization claim"}
    finally:c.rollback()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path)
    keys=("before","after","policy","plan","promotion","packet","admission","approval")
    for k in keys:p.add_argument(k,type=Path)
    p.add_argument("--pin",required=True);p.add_argument("--receipt-pin",required=True);a=p.parse_args();c=None
    try:c=ge.open_read(a.workspace);sys.stdout.buffer.write(lb.enc(audit(c,*[lb.bounded(getattr(a,k)) for k in keys],a.pin,a.receipt_pin)))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
