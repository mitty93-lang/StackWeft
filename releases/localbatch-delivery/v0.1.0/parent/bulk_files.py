"""Run LocalBatch bulk inference directly from independently pinned dataset files."""
import argparse,csv,io,json,sqlite3,sys,zipfile
from pathlib import Path
import localbatch as lb
import bulk_score
def load(root,raw,pin):
    if lb.digest(raw)!=lb.pin(pin):raise ValueError("manifest pin mismatch")
    d=lb.decode(raw);lb.fields(d,("schema","batch","inputs"))
    if d["schema"]!="stackweft.bulk-files.v1" or type(d["inputs"])is not list or not 1<=len(d["inputs"])<=16:raise ValueError("invalid file manifest")
    if root.is_symlink() or not root.is_dir():raise ValueError("regular dataset directory required")
    seen=set();assembled=[];evidence=[]
    for m in d["inputs"]:
        lb.fields(m,("model","version","model_pin","files"))
        if type(m["files"])is not list or not 1<=len(m["files"])<=32:raise ValueError("invalid file list")
        rows=[]
        for f in m["files"]:
            lb.fields(f,("name","format","sha256"));name=f["name"]
            if type(name)is not str or len(name)>128 or Path(name).name!=name or name in (".","..") or "\\" in name or name in seen:raise ValueError("duplicate or unsafe dataset name")
            seen.add(name);data=lb.bounded(root/name)
            if lb.digest(data)!=lb.pin(f["sha256"]):raise ValueError("dataset digest mismatch")
            if f["format"]=="native-json":
                obj=lb.decode(data);lb.fields(obj,("rows",));part=obj["rows"]
                if type(part)is not list:raise ValueError("expected native rows")
            elif f["format"]=="weightvault-csv":
                reader=csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True)
                if next(reader,None)!=["type","hour","weekend"]:raise ValueError("unexpected CSV header")
                part=[]
                for row in reader:
                    if len(row)!=3 or row[1] not in {str(i) for i in range(24)} or row[2] not in ("true","false"):raise ValueError("invalid CSV row")
                    part.append({"type":row[0],"hour":int(row[1]),"weekend":row[2]=="true"})
            else:raise ValueError("unsupported dataset format")
            if not part:raise ValueError("empty dataset")
            rows.extend(part);evidence.append({"model":m["model"],"name":name,"sha256":f["sha256"],"rows":len(part)})
            if len(rows)>32000:raise ValueError("too many rows")
        assembled.append({k:m[k] for k in ("model","version","model_pin")}|{"rows":rows})
    # Bind independent source-manifest provenance to the native batch identity.
    # A changed manifest is a distinct submission even if decoded rows coincide.
    batch="files-"+lb.digest(lb.enc([lb.nz(d["batch"]),pin]))[:48]
    source=lb.enc({"schema":"stackweft.bulk-score.v1","batch":batch,"inputs":assembled})
    bulk_score.parse(source,lb.digest(source))
    return source,evidence
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("workspace",type=Path);p.add_argument("root",type=Path);p.add_argument("manifest",type=Path);p.add_argument("--pin",required=True);a=p.parse_args();c=None
    try:
        raw=lb.bounded(a.manifest);source,evidence=load(a.root,raw,a.pin)
        c=lb.open_db(a.workspace);result=bulk_score.score(c,source,lb.digest(source))
        sys.stdout.buffer.write(lb.enc({"schema":"stackweft.bulk-files-result.v1","manifest_sha256":a.pin,"datasets":evidence,"native_result":result}))
    except (OSError,ValueError,KeyError,TypeError,OverflowError,UnicodeError,csv.Error,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
    finally:
        if c is not None:c.close()
if __name__=="__main__":main()
