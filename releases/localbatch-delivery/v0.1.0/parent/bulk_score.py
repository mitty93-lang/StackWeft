"""Score a multi-model dataset in deterministic bounded chunks with exact version pins."""
import argparse,json,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import group_submit as gs, group_run as gr, group_export as ge
def parse(raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("approved bulk document digest mismatch")
    d=lb.decode(raw);lb.fields(d,("schema","batch","inputs"))
    if d["schema"]!="stackweft.bulk-score.v1" or type(d["inputs"])is not list or not 1<=len(d["inputs"])<=16:raise ValueError("invalid bulk document")
    batch=lb.nz(d["batch"]);models={};jobs=[];slices=[]
    for item in d["inputs"]:
        lb.fields(item,("model","version","model_pin","rows"))
        m,v,h=lb.nz(item["model"]),lb.nz(item["version"]),lb.pin(item["model_pin"])
        if m in models:raise ValueError("duplicate logical model")
        rows=item["rows"]
        if type(rows)is not list or not 1<=len(rows)<=32000:raise ValueError("row count outside bounds")
        models[m]=(v,h);start=len(jobs)
        for i in range(0,len(rows),lb.MAX_ROWS):
            n=len(jobs)
            j="bulk-"+lb.digest(lb.enc([batch,pin,n]))[:48]
            jobs.append({"job":j,"model":m,"input":{"rows":rows[i:i+lb.MAX_ROWS]}})
        slices.append((m,start,len(jobs),len(rows)))
    if not 2<=len(jobs)<=32:raise ValueError("requires two to 32 native chunks")
    packet=lb.enc({"schema":"stackweft.group-submit.v1","jobs":jobs})
    if len(packet)>lb.LIMIT:raise ValueError("native chunk packet too large")
    return models,slices,packet
def score(c,raw,pin):
    expected,slices,packet=parse(raw,pin);pp=lb.digest(packet)
    with lb.tx(c):
        # If a receipt exists, bind replay to original versions irrespective of current active versions.
        table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='submission_receipt'").fetchone()
        if table is not None and tuple(table)!=("table",gs.DDL):raise ValueError("unsupported receipt table")
        old=table is not None and c.execute("SELECT 1 FROM submission_receipt WHERE pin=?",(pp,)).fetchone()
        if not old:
            for m,(v,h) in expected.items():
                a=c.execute("SELECT version FROM active WHERE name=?",(m,)).fetchone()
                if a is None or a[0]!=v or lb.lookup(c,m,v)["pin"]!=h:raise ValueError("active version differs from approved input")
        r=gs.submit(c,packet,pp);rp=lb.digest(lb.enc(r))
        for j in r["jobs"]:
            if (j["version"],j["model_pin"])!=expected[j["model"]]:raise ValueError("submission version mismatch")
        gr.run(c,packet,pp,rp)
        report=json.loads(ge.export(c,packet,pp,rp));results=[]
        for m,first,last,n in slices:
            group=report["jobs"][first:last];merged=[];adapter=group[0]["receipt"]["adapter"]
            field="predictions" if adapter=="sparseloom-json-v1" else "rows"
            for j in group:
                if j["receipt"]["adapter"]!=adapter:raise ValueError("chunk adapter mismatch")
                merged.extend(j["result"][field])
            if len(merged)!=n:raise ValueError("merged row count mismatch")
            result={field:merged}
            if field=="rows":
                modes={x["result"]["model"] for x in group}
                if len(modes)!=1:raise ValueError("native model output mismatch")
                result["model"]=modes.pop()
            results.append({"model":m,"version":expected[m][0],"model_pin":expected[m][1],"rows":n,"chunks":last-first,"result":result,"result_sha256":lb.digest(lb.enc(result))})
        response={"schema":"stackweft.bulk-score-result.v1","input_sha256":pin,"submission_sha256":pp,"submission_receipt_sha256":rp,"rows":sum(x["rows"] for x in results),"models":results}
        if len(lb.enc(response))>32*lb.LIMIT:raise ValueError("merged output too large")
        return response
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("input",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:
        raw=lb.bounded(a.input);parse(raw,a.pin);c=lb.open_db(a.workspace);sys.stdout.buffer.write(lb.enc(score(c,raw,a.pin)))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
