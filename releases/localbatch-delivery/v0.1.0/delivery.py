"""LocalBatch Delivery Desk: offline, pinned batch delivery and read-only recovery."""
import argparse,io,json,os,sqlite3,sys,tempfile,zipfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'parent'))
import localbatch as lb,bulk_files as bf,bulk_score as bs,bulk_result_bundle as br,group_export as ge,group_submit as gs
CREDIT=lb.CREDIT
MAX=64*lb.LIMIT
def source(root,manifest,pin):
 raw=lb.bounded(Path(manifest));assembled,evidence=bf.load(Path(root),raw,pin)
 expected,slices,packet=bs.parse(assembled,lb.digest(assembled))
 return raw,assembled,evidence,expected,slices,packet
def receipt(c,packet):
 pp=lb.digest(packet)
 table=c.execute("SELECT type,sql FROM sqlite_master WHERE name='submission_receipt'").fetchone()
 if table is None:return None
 if tuple(table)!=("table",gs.DDL):raise ValueError("unsupported receipt table")
 row=c.execute("SELECT * FROM submission_receipt WHERE pin=?",(pp,)).fetchone()
 if row is None:return None
 r=gs.checked(c,row,pp,gs.parse(packet))
 return r,lb.digest(lb.enc(r))
def preflight(c,assembled,expected,packet):
 r=receipt(c,packet);items=gs.parse(packet);models={}
 for m,(v,h) in expected.items():
  if r is None:
   active=c.execute("SELECT version FROM active WHERE name=?",(m,)).fetchone()
   if active is None or active[0]!=v:raise ValueError("active version differs from manifest")
  row=lb.lookup(c,m,v)
  if row["pin"]!=h:raise ValueError("registry model pin mismatch")
  if r is None:manifest,adapter=lb.stored(row)
  else:
   manifest=lb.manifest(bytes(row["manifest"]),row["pin"]);adapter=lb.make_adapter(manifest,lb.zip_read(bytes(row["contents"]),manifest))
  models[m]=(adapter,manifest["adapter"])
 for _,m,_,_,data in items:models[m][0].inputs(data)
 if r:
  for j in r[0]["jobs"]:
   if (j["version"],j["model_pin"])!=expected[j["model"]]:raise ValueError("original receipt differs from manifest")
  states=[lb.jo(c,j["job"])["status"] for j in r[0]["jobs"]]
  state="complete" if all(s=="complete" for s in states) else "admitted"
 else:state="ready"
 return {"schema":"stackweft.delivery-plan.v1","state":state,"native_input_sha256":lb.digest(assembled),"submission_sha256":lb.digest(packet),"receipt_sha256":r[1] if r else None,"models":[{"model":m,"version":v,"pin":h,"adapter":models[m][1]} for m,(v,h) in expected.items()],"jobs":len(items),"credit":CREDIT}
def read_plan(workspace,root,manifest,pin):
 raw,assembled,evidence,expected,slices,packet=source(root,manifest,pin)
 c=ge.open_read(Path(workspace));c.execute("BEGIN")
 try:return preflight(c,assembled,expected,packet)|{"manifest_sha256":pin,"datasets":evidence}
 finally:c.rollback();c.close()
def replay(c,assembled,expected,slices,packet):
 plan=preflight(c,assembled,expected,packet)
 if plan["state"]!="complete":raise ValueError("complete committed native group required; run the explicitly pinned delivery first")
 pp=lb.digest(packet);rp=plan["receipt_sha256"]
 report=br.decode(ge.export(c,packet,pp,rp));results=[]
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
 return {"schema":"stackweft.bulk-score-result.v1","input_sha256":lb.digest(assembled),"submission_sha256":pp,"submission_receipt_sha256":rp,"rows":sum(x["rows"] for x in results),"models":results}
def output_bytes(raw,pin,evidence,result):
 result_raw=lb.enc({"schema":"stackweft.bulk-files-result.v1","manifest_sha256":pin,"datasets":evidence,"native_result":result})
 with tempfile.TemporaryDirectory() as d:
  path=Path(d)/"results.zip";export=br.export(result_raw,lb.digest(result_raw),path);result_zip=lb.bounded(path,br.MAX)
 summary={"schema":"stackweft.batch-delivery.v1","manifest_sha256":pin,"native_result_sha256":lb.digest(result_raw),"aligned_bundle_sha256":lb.digest(result_zip),"native_submission_sha256":result["submission_sha256"],"native_receipt_sha256":result["submission_receipt_sha256"],"rows":result["rows"],"datasets":[{"name":v["name"],"sha256":v["sha256"],"model":v["model"],"rows":v["rows"]} for v in evidence],"credit":CREDIT}
 lines=["# LocalBatch batch delivery","","Rows: "+str(summary["rows"]),"Source datasets: "+str(len(evidence)),"Manifest SHA-256: "+pin,"","Native model versions remain individually pinned. No source rows or model files are included in this result archive.",""]
 for x in summary["datasets"]:lines.append("- "+x["model"]+" / "+x["name"]+": "+str(x["rows"])+" rows")
 lines+=["",CREDIT]
 files={"dataset-manifest.json":raw,"native-result.json":result_raw,"aligned-results.zip":result_zip,"delivery-receipt.json":lb.enc(summary),"README.md":("\n".join(lines)+"\n").encode("utf-8")}
 files["SHA256SUMS"]=("".join(lb.digest(v)+"  "+k+"\n" for k,v in sorted(files.items()))).encode()
 out=io.BytesIO()
 with zipfile.ZipFile(out,"w") as z:
  for k,v in sorted(files.items()):
   i=zipfile.ZipInfo(k,(2026,12,23,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 blob=out.getvalue()
 if len(blob)>MAX:raise ValueError("delivery packet exceeds bound")
 return blob,summary
def packet_existing(workspace,root,manifest,pin):
 raw,assembled,evidence,expected,slices,packet=source(root,manifest,pin)
 c=ge.open_read(Path(workspace));c.execute("BEGIN")
 try:result=replay(c,assembled,expected,slices,packet)
 finally:c.rollback();c.close()
 return output_bytes(raw,pin,evidence,result)
def fresh(out):
 out=Path(out)
 if out.exists() or out.is_symlink() or not out.parent.is_dir() or out.parent.is_symlink():raise ValueError("fresh regular output path required")
 return out
def atomic(out,blob):
 out=fresh(out);fd,tmp=tempfile.mkstemp(prefix=".delivery-",dir=out.parent)
 try:
  with os.fdopen(fd,"wb") as f:f.write(blob);f.flush();os.fsync(f.fileno())
  if lb.bounded(Path(tmp),MAX)!=blob:raise ValueError("staged delivery mismatch")
  os.link(tmp,out)
 finally:os.unlink(tmp)
def run(workspace,root,manifest,pin,out):
 out=fresh(out);raw,assembled,evidence,expected,slices,packet=source(root,manifest,pin)
 c=lb.open_db(Path(workspace))
 try:
  preflight(c,assembled,expected,packet)
  completed=bs.score(c,assembled,lb.digest(assembled))
 finally:c.close()
 # Independent read-only replay: output recovery never creates or admits another native job.
 blob,summary=packet_existing(workspace,root,manifest,pin)
 if summary["native_result_sha256"]!=lb.digest(lb.enc({"schema":"stackweft.bulk-files-result.v1","manifest_sha256":pin,"datasets":evidence,"native_result":completed})):raise ValueError("committed native delivery changed")
 atomic(out,blob);return summary|{"delivery_sha256":lb.digest(blob),"bytes":len(blob)}
def recover(workspace,root,manifest,pin,out):
 out=fresh(out);blob,summary=packet_existing(workspace,root,manifest,pin);atomic(out,blob);return summary|{"delivery_sha256":lb.digest(blob),"bytes":len(blob)}
def verify(workspace,root,manifest,pin,packet):
 blob,summary=packet_existing(workspace,root,manifest,pin);received=lb.bounded(Path(packet),MAX)
 if blob!=received:raise ValueError("delivery differs from exact read-only native replay")
 return {"verified":True,"delivery_sha256":lb.digest(blob),"rows":summary["rows"],"manifest_sha256":pin}
def main():
 p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest="cmd",required=True)
 for k in ("plan","run","recover","verify"):
  a=subs.add_parser(k);a.add_argument("workspace",type=Path);a.add_argument("datasets",type=Path);a.add_argument("manifest",type=Path);a.add_argument("--pin",required=True)
  if k!="plan":a.add_argument("output",type=Path)
 a=p.parse_args()
 try:
  f={"plan":read_plan,"run":run,"recover":recover,"verify":verify}[a.cmd];args=[a.workspace,a.datasets,a.manifest,a.pin]
  if a.cmd!="plan":args.append(a.output)
  print(lb.enc(f(*args)).decode(),end="");return 0
 except (OSError,ValueError,KeyError,TypeError,OverflowError,UnicodeError,sqlite3.Error,zipfile.BadZipFile) as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
