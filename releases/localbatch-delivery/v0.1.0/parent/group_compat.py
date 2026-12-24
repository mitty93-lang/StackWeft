"""Read-only reviewed output compatibility gate for two native result groups."""
import argparse,json,sqlite3,sys,zipfile,math
from fractions import Fraction as F
from pathlib import Path
from collections import defaultdict
import localbatch as lb
import group_export as ge

def evaluate(c,a,b,policy,policy_pin):
    if lb.digest(policy)!=lb.pin(policy_pin):raise ValueError("approved policy pin mismatch")
    p=lb.decode(policy);lb.fields(p,("schema","before","after","limits"))
    if p["schema"]!="stackweft.group-compatibility.v1":raise ValueError("unsupported policy")
    for k in ("before","after"):
        lb.fields(p[k],("packet_sha256","receipt_sha256"))
    if p["before"]==p["after"]:raise ValueError("two separately approved groups required")
    before=json.loads(ge.export(c,a,p["before"]["packet_sha256"],p["before"]["receipt_sha256"]))
    after=json.loads(ge.export(c,b,p["after"]["packet_sha256"],p["after"]["receipt_sha256"]))
    return compare(before,after,p["limits"],policy_pin)

def compare(before,after,limits_policy,policy_pin):
    if before["job_count"]!=after["job_count"]:raise ValueError("different group size")
    stats={};pairs=[]
    for u,v in zip(before["jobs"],after["jobs"]):
        x,y=u["receipt"],v["receipt"]
        for k in ("model","input_sha256","rows","data_source_sha256","adapter"):
            if x[k]!=y[k]:raise ValueError("group member mismatch: "+k)
        if x["job"]==y["job"] or x["version"]==y["version"] or x["model_manifest_sha256"]==y["model_manifest_sha256"]:raise ValueError("distinct pinned versions and jobs required")
        n=x["model"];ad=x["adapter"];z=stats.setdefault(n,{"adapter":ad,"rows":0,"changed":0,"abs_sum":F(0),"max_abs":F(0)})
        if z["adapter"]!=ad:raise ValueError("mixed adapter")
        if ad=="sparseloom-json-v1":
            ar,br=u["result"]["predictions"],v["result"]["predictions"]
            if len(ar)!=x["rows"] or len(br)!=x["rows"]:raise ValueError("row count mismatch")
            z["changed"]+=sum(j["class"]!=k["class"] for j,k in zip(ar,br))
        elif ad=="weightvault-f64-v1":
            ar,br=u["result"]["rows"],v["result"]["rows"]
            if len(ar)!=x["rows"] or len(br)!=x["rows"]:raise ValueError("row count mismatch")
            for j,k in zip(ar,br):
                old,new=j["historical_reference_reactions"],k["historical_reference_reactions"]
                if type(old) not in (int,float) or type(new) not in (int,float) or not math.isfinite(old) or not math.isfinite(new):raise ValueError("nonnumeric output")
                delta=abs(F(str(new))-F(str(old)))
                z["changed"]+=bool(delta);z["abs_sum"]+=delta;z["max_abs"]=max(z["max_abs"],delta)
        else:raise ValueError("unsupported adapter")
        z["rows"]+=x["rows"];pairs.append({"before_result_sha256":x["result_sha256"],"after_result_sha256":y["result_sha256"],"input_sha256":x["input_sha256"],"rows":x["rows"]})
    if type(limits_policy)is not dict or set(limits_policy)!=set(stats):raise ValueError("each exact model requires one policy")
    results=[]
    for n,z in sorted(stats.items()):
        lim=limits_policy[n];m=z["rows"];rate=F(z["changed"],m)
        fields=("max_changed_fraction",) if z["adapter"]=="sparseloom-json-v1" else ("max_changed_fraction","max_mean_abs_delta","max_abs_delta")
        lb.fields(lim,fields)
        def bound(k):
            v=lim[k]
            if type(v)is not str or not 1<=len(v)<=100:raise ValueError("expected exact decimal or fraction string")
            f=F(v)
            if not 0<=f<=10**9:raise ValueError("invalid limit")
            return f
        maxrate=bound("max_changed_fraction")
        if maxrate>1:raise ValueError("fraction exceeds 1")
        measures={"changed_fraction":rate};limits={"changed_fraction":maxrate}
        if len(fields)>1:
            measures|={"mean_abs_delta":z["abs_sum"]/m,"max_abs_delta":z["max_abs"]}
            limits|={"mean_abs_delta":bound("max_mean_abs_delta"),"max_abs_delta":bound("max_abs_delta")}
        checks=[{"metric":k,"observed":str(x),"limit":str(limits[k]),"holds":x<=limits[k]} for k,x in measures.items()]
        results.append({"model":n,"adapter":z["adapter"],"rows":m,"changed_rows":z["changed"],"checks":checks,"compatibility_pass":all(x["holds"] for x in checks)})
    return {"schema":"stackweft.group-compatibility-result.v1","policy_sha256":policy_pin,"pairs":pairs,"rows":sum(z["rows"] for z in results),"models":results,
            "status":"pass" if all(z["compatibility_pass"] for z in results) else "hold","scope":"output change tolerance only; no accuracy or promotion claim"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("before",type=Path);p.add_argument("after",type=Path);p.add_argument("policy",type=Path);p.add_argument("--policy-pin",required=True);a=p.parse_args();c=None
    try:
        c=ge.open_read(a.workspace);r=evaluate(c,lb.bounded(a.before),lb.bounded(a.after),lb.bounded(a.policy),a.policy_pin);sys.stdout.buffer.write(lb.enc(r));return 0 if r["status"]=="pass" else 1
    except (OSError,ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
