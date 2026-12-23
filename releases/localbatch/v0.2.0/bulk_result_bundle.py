"""Export exact pinned bulk inference results by source dataset into local CSV and JSONL."""
import argparse,csv,io,json,math,os,sys,tempfile,zipfile
from pathlib import Path
import localbatch as lb
MAX=32*lb.LIMIT
def decode(raw):
    if len(raw)>MAX:raise ValueError("export exceeds bound")
    def unique(rows):
        d={}
        for k,v in rows:
            if k in d:raise ValueError("duplicate JSON field")
            d[k]=v
        return d
    def reject(x):raise ValueError("non-finite field")
    return json.loads(raw,object_pairs_hook=unique,parse_constant=reject)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def row_csv(row,kind):
    if kind=="predictions":
        lb.fields(row,("class","scores","winning_margin"))
        # Prefix class labels as text, so a model-provided label cannot be a spreadsheet formula.
        if type(row["class"])is not str or not 1<=len(row["class"])<=64 or not finite(row["winning_margin"]) or type(row["scores"])is not dict or any(not finite(x) for x in row["scores"].values()):raise ValueError("invalid classifier output")
        return ["class:"+row["class"],row["winning_margin"],json.dumps(row["scores"],sort_keys=True,separators=(",",":"),allow_nan=False)]
    lb.fields(row,("historical_reference_reactions",))
    v=row["historical_reference_reactions"]
    if not finite(v):raise ValueError("invalid numeric prediction")
    return [v]
def export(raw,pin,dest):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("result digest mismatch")
    d=decode(raw);lb.fields(d,("schema","manifest_sha256","datasets","native_result"))
    if d["schema"]!="stackweft.bulk-files-result.v1":raise ValueError("unsupported bulk-file output")
    n=d["native_result"];lb.fields(n,("schema","input_sha256","submission_sha256","submission_receipt_sha256","rows","models"))
    if n["schema"]!="stackweft.bulk-score-result.v1":raise ValueError("unsupported native result")
    for h in (d["manifest_sha256"],n["input_sha256"],n["submission_sha256"],n["submission_receipt_sha256"]):lb.pin(h)
    models={};offset={};files={};descriptors=[]
    for m in n["models"]:
        lb.fields(m,("model","version","model_pin","rows","chunks","result","result_sha256"));name=lb.nz(m["model"]);lb.nz(m["version"]);lb.pin(m["model_pin"])
        if name in models or lb.digest(lb.enc(m["result"]))!=m["result_sha256"]:raise ValueError("invalid model output")
        r=m["result"];kind="predictions" if "predictions" in r else "rows"
        lb.fields(r,("predictions",) if kind=="predictions" else ("rows","model"))
        if type(r[kind])is not list or type(m["rows"])is not int or len(r[kind])!=m["rows"]:raise ValueError("row count mismatch")
        models[name]=(m,kind,r[kind]);offset[name]=0
    if not models or sum(x[0]["rows"] for x in models.values())!=n["rows"]:raise ValueError("total row count mismatch")
    seen=set()
    for idx,f in enumerate(d["datasets"],1):
        lb.fields(f,("model","name","sha256","rows"));lb.pin(f["sha256"]);name=f["model"];m,kind,rows=models[name]
        k=f["rows"]
        if type(k)is not int or k<1 or offset[name]+k>len(rows) or f["name"] in seen:raise ValueError("invalid source row range")
        seen.add(f["name"]);start=offset[name];selected=rows[start:start+k];offset[name]+=k
        csvbuf=io.StringIO(newline="");w=csv.writer(csvbuf,lineterminator="\n")
        w.writerow(["source_row","class_label","winning_margin","scores_json"] if kind=="predictions" else ["source_row","historical_reference_reactions"])
        lines=[]
        for i,r in enumerate(selected,1):w.writerow([i,*row_csv(r,kind)]);lines.append(json.dumps(r,sort_keys=True,separators=(",",":"),allow_nan=False))
        cn=f"dataset-{idx:03d}.csv";jn=f"dataset-{idx:03d}.jsonl";files[cn]=csvbuf.getvalue().encode();files[jn]=("\n".join(lines)+"\n").encode()
        descriptors.append({"source_name":f["name"],"source_sha256":f["sha256"],"model":name,"version":m["version"],"model_pin":m["model_pin"],"first_model_row":start+1,"rows":k,"csv":cn,"jsonl":jn,"csv_sha256":lb.digest(files[cn]),"jsonl_sha256":lb.digest(files[jn])})
    if any(offset[m]!=len(v[2]) for m,v in models.items()):raise ValueError("source ranges incomplete")
    receipt={"schema":"stackweft.bulk-result-bundle.v1","result_sha256":pin,"manifest_sha256":d["manifest_sha256"],"rows":n["rows"],"datasets":descriptors}
    files["manifest.json"]=lb.enc(receipt);buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,23,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,b)
    blob=buf.getvalue()
    if len(blob)>MAX:raise ValueError("bundle exceeds bound")
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if any(z.read(k)!=v for k,v in files.items()):raise ValueError("bundle readback mismatch")
    if dest.exists() or dest.is_symlink():raise ValueError("new output required")
    fd,tmp=tempfile.mkstemp(prefix=".bulk-result-",dir=dest.parent)
    try:
        with os.fdopen(fd,"wb") as f:f.write(blob);f.flush();os.fsync(f.fileno())
        if lb.bounded(Path(tmp),MAX)!=blob:raise ValueError("staging mismatch")
        os.link(tmp,dest)
    finally:os.unlink(tmp)
    return {**receipt,"bundle_sha256":lb.digest(blob)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("result",type=Path);p.add_argument("output",type=Path);p.add_argument("--pin",required=True);a=p.parse_args()
    try:sys.stdout.buffer.write(lb.enc(export(lb.bounded(a.result,MAX),a.pin,a.output)))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":main()
