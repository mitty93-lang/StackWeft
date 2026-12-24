"""Consume an exact local shadow review bundle only with a separately pinned approval."""
import argparse,io,sqlite3,stat,sys,zipfile
from pathlib import Path
import localbatch as lb
import shadow_promote as sp
FILES={"shadow-policy.json","shadow-result.json","promotion-plan.json","review.json"}
def validate(raw,pin,approval,ap):
    if lb.digest(raw)!=lb.pin(pin) or lb.digest(approval)!=lb.pin(ap):raise ValueError("review or approval digest mismatch")
    a=lb.decode(approval);lb.fields(a,("schema","policy_sha256","shadow_sha256","plan_sha256"))
    if a["schema"]!="stackweft.shadow-promotion.v1":raise ValueError("separate promotion approval required")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        members=z.infolist()
        if len(members)!=len(FILES) or set(x.filename for x in members)!=FILES:raise ValueError("unexpected review archive members")
        files={}
        for i in members:
            if i.is_dir() or stat.S_ISLNK(i.external_attr>>16) or i.flag_bits&1 or i.file_size>lb.LIMIT:raise ValueError("invalid member metadata")
            with z.open(i) as f:b=f.read(i.file_size+1)
            if len(b)!=i.file_size:raise ValueError("member size mismatch")
            files[i.filename]=b
    p,r,pl=(files[n] for n in ("shadow-policy.json","shadow-result.json","promotion-plan.json"))
    observed=lb.decode(r);report=lb.decode(files["review.json"])
    expected={"schema":"stackweft.shadow-review.v1","status":"ready_for_review","policy_sha256":lb.digest(p),"shadow_sha256":lb.digest(r),"plan_sha256":lb.digest(pl),"rows":observed["rows"],"approval_required":True}
    if observed["status"]!="pass" or report!=expected:raise ValueError("review held or inconsistent")
    if any(a[k]!=expected[k] for k in ("policy_sha256","shadow_sha256","plan_sha256")):raise ValueError("approval differs from review")
    return p,pl
def apply(c,packet,bundle,pin,approval,ap):
    p,pl=validate(bundle,pin,approval,ap)
    return sp.apply(c,packet,p,pl,approval,ap)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path);p.add_argument("review",type=Path);p.add_argument("approval",type=Path);p.add_argument("--review-pin",required=True);p.add_argument("--approval-pin",required=True);a=p.parse_args();c=None
    try:
        b=lb.bounded(a.review,8*lb.LIMIT);ap=lb.bounded(a.approval);packet=lb.bounded(a.packet)
        validate(b,a.review_pin,ap,a.approval_pin)
        c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(apply(c,packet,b,a.review_pin,ap,a.approval_pin)))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
