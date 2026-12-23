"""Score pinned inactive local model candidates without switching or writing the model registry."""
import argparse,json,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_export as ge
import group_submit as gs
import group_compat as gc
def evaluate(c,packet,policy,pin):
    if lb.digest(policy)!=lb.pin(pin):raise ValueError("policy digest mismatch")
    p=lb.decode(policy);lb.fields(p,("schema","baseline_packet_sha256","baseline_receipt_sha256","candidates","limits"))
    if p["schema"]!="stackweft.shadow-compare.v1" or type(p["candidates"])is not dict:raise ValueError("invalid shadow policy")
    own=not c.in_transaction
    if own:c.execute("BEGIN")
    try:
        base=json.loads(ge.export(c,packet,p["baseline_packet_sha256"],p["baseline_receipt_sha256"]))
        items=gs.parse(packet)
        if set(p["candidates"])!={x[1] for x in items}:raise ValueError("candidate scope mismatch")
        new=[]
        for (job,n,raw,h,data),old in zip(items,base["jobs"]):
            t=p["candidates"][n];lb.fields(t,("version","model_pin"));v=lb.nz(t["version"]);model=lb.lookup(c,n,v)
            if model["pin"]!=lb.pin(t["model_pin"]):raise ValueError("candidate model pin mismatch")
            current=c.execute("SELECT version FROM active WHERE name=?",(n,)).fetchone()
            if current is None or current["version"]!=old["receipt"]["version"] or v==current["version"]:raise ValueError("baseline must remain active and candidate inactive")
            mf,adapter=lb.stored(model);o=adapter.score(data);b=lb.enc(o)
            if len(b)>lb.LIMIT or len(adapter.inputs(data))!=old["receipt"]["rows"]:raise ValueError("candidate result size mismatch")
            r={**old["receipt"],"job":"shadow-"+lb.digest(raw+job.encode())[:48],"version":v,"model_manifest_sha256":model["pin"],"result_sha256":lb.digest(b),"data_source_sha256":mf["provenance_sha256"],"adapter":mf["adapter"]}
            new.append({"receipt":r,"result":o})
        result=gc.compare(base,{"job_count":len(new),"jobs":new},p["limits"],pin)
        return {**result,"schema":"stackweft.shadow-compare-result.v1","candidate_results":[x["receipt"] for x in new],"scope":"read-only native candidate score; no committed candidate job or promotion"}
    finally:
        if own:c.rollback()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("packet",type=Path);p.add_argument("policy",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:
        c=ge.open_read(a.workspace);r=evaluate(c,lb.bounded(a.packet),lb.bounded(a.policy),a.pin);sys.stdout.buffer.write(lb.enc(r));return 0 if r["status"]=="pass" else 1
    except (OSError,ValueError,KeyError,TypeError,OverflowError,ZeroDivisionError,RecursionError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":raise SystemExit(main())
