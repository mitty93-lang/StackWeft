"""LocalBatch recipient-side review of an independently pinned delivery packet."""
import argparse,csv,hashlib,html,io,json,math,os,re,stat,sys,tempfile,zipfile
from pathlib import Path
MAX=64_000_000;MAX_ROWS=100_000;MAX_SELECTED=2000
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
OUTER={"README.md","SHA256SUMS","aligned-results.zip","dataset-manifest.json","delivery-receipt.json","native-result.json"}
TAGS={"reviewed","flagged","deferred"}
def digest(b):return hashlib.sha256(b).hexdigest()
def pin(x):
 if type(x)is not str or not re.fullmatch("[0-9a-f]{64}",x):raise ValueError("exact lowercase SHA-256 required")
 return x
def enc(x):return (json.dumps(x,ensure_ascii=True,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def compact(x):return json.dumps(x,sort_keys=True,separators=(",",":"),allow_nan=False)
def strict(b):
 def uniq(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError("duplicate JSON field")
   d[k]=v
  return d
 def reject(x):raise ValueError("non-finite JSON")
 return json.loads(b,object_pairs_hook=uniq,parse_constant=reject)
def fields(x,names):
 if type(x)is not dict or set(x)!=set(names.split()):raise ValueError("unexpected record fields")
def need(x,msg):
 if not x:raise ValueError(msg)
def natural(x,minimum=1,maximum=MAX_ROWS):return type(x)is int and minimum<=x<=maximum
def name(x):return type(x)is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,119}",x)) and x not in (".","..")
def ident(x):return type(x)is str and bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}",x))
def finite(x):return type(x)in (int,float) and math.isfinite(x)
def read(path,maxsize=MAX):
 p=Path(path)
 if p.is_symlink() or not p.is_file() or p.stat().st_size>maxsize:raise ValueError("bounded regular input required")
 with p.open("rb") as f:b=f.read(maxsize+1)
 need(len(b)<=maxsize,"input too large")
 return b
def unpack(raw,expected=None):
 need(len(raw)<=MAX,"archive exceeds bound")
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  info=z.infolist();names=[i.filename for i in info]
  need(1<=len(info)<=201 and len(names)==len(set(names)),"duplicate or excessive zip members")
  if expected is not None:need(set(names)==set(expected),"unexpected archive member set")
  need(sum(i.file_size for i in info)<=MAX,"inflated archive exceeds bound")
  files={}
  for i in info:
   mode=(i.external_attr>>16)&0xffff
   need(name(i.filename) and not i.is_dir() and not (i.flag_bits&1) and i.compress_type in (zipfile.ZIP_STORED,zipfile.ZIP_DEFLATED) and (stat.S_IFMT(mode) in (0,stat.S_IFREG)),"unsafe archive member")
   with z.open(i) as f:b=f.read(i.file_size+1)
   need(len(b)==i.file_size,"archive member size mismatch");files[i.filename]=b
  return files
def sums(files):
 return "".join(digest(v)+"  "+k+"\n" for k,v in sorted(files.items()) if k!="SHA256SUMS").encode()
def normalize_row(row,kind):
 if kind=="predictions":
  fields(row,"class scores winning_margin");need(type(row["class"])is str and 1<=len(row["class"])<=64 and not any(ord(x)<32 or ord(x)==127 for x in row["class"]),"classifier label invalid")
  scores=row["scores"];need(type(scores)is dict and 1<=len(scores)<=256 and row["class"] in scores and all(type(k)is str and 1<=len(k)<=64 and finite(v) for k,v in scores.items()) and finite(row["winning_margin"]),"classifier fields invalid")
  return ["class:"+row["class"],row["winning_margin"],compact(scores)]
 fields(row,"historical_reference_reactions");need(finite(row["historical_reference_reactions"]),"numeric field invalid")
 return [row["historical_reference_reactions"]]
def csv_content(rows,kind):
 b=io.StringIO(newline="");w=csv.writer(b,lineterminator="\n");w.writerow(["source_row","class_label","winning_margin","scores_json"] if kind=="predictions" else ["source_row","historical_reference_reactions"])
 for i,r in enumerate(rows,1):w.writerow([i,*normalize_row(r,kind)])
 return b.getvalue().encode()
def load_packet(path,digest_pin):
 raw=read(path);need(digest(raw)==pin(digest_pin),"independent delivery SHA-256 mismatch");files=unpack(raw,OUTER)
 need(files["SHA256SUMS"]==sums(files),"outer manifest mismatch")
 r=strict(files["delivery-receipt.json"]);fields(r,"schema manifest_sha256 native_result_sha256 aligned_bundle_sha256 native_submission_sha256 native_receipt_sha256 rows datasets credit")
 need(r["schema"]=="stackweft.batch-delivery.v1" and natural(r["rows"]),"unsupported delivery receipt")
 for k,f in [("manifest_sha256","dataset-manifest.json"),("native_result_sha256","native-result.json"),("aligned_bundle_sha256","aligned-results.zip")]:need(pin(r[k])==digest(files[f]),"delivery member binding mismatch")
 pin(r["native_submission_sha256"]);pin(r["native_receipt_sha256"])
 native=strict(files["native-result.json"]);fields(native,"schema manifest_sha256 datasets native_result");need(native["schema"]=="stackweft.bulk-files-result.v1" and native["manifest_sha256"]==r["manifest_sha256"] and enc(native["datasets"])==enc(r["datasets"]),"native packet lineage mismatch")
 n=native["native_result"];fields(n,"schema input_sha256 submission_sha256 submission_receipt_sha256 rows models")
 need(n["schema"]=="stackweft.bulk-score-result.v1" and natural(n["rows"]) and n["rows"]==r["rows"] and n["submission_sha256"]==r["native_submission_sha256"] and n["submission_receipt_sha256"]==r["native_receipt_sha256"],"native receipt mismatch");pin(n["input_sha256"])
 need(type(n["models"])is list and 1<=len(n["models"])<=100,"native model roster invalid")
 models={};offset={}
 for m in n["models"]:
  fields(m,"model version model_pin rows chunks result result_sha256");key=m["model"]
  need(ident(key) and ident(m["version"]) and key not in models and natural(m["rows"]) and natural(m["chunks"],1,m["rows"]),"native model invalid")
  pin(m["model_pin"]);need(pin(m["result_sha256"])==digest(enc(m["result"])),"native result digest mismatch")
  res=m["result"];kind="predictions" if type(res)is dict and "predictions" in res else "rows";fields(res,"predictions" if kind=="predictions" else "rows model")
  if kind=="rows":need(ident(res["model"]),"numeric model identity invalid")
  values=res[kind];need(type(values)is list and len(values)==m["rows"],"native row count mismatch")
  for row in values:normalize_row(row,kind)
  models[key]=(m,kind,values);offset[key]=0
 need(sum(m[0]["rows"] for m in models.values())==n["rows"],"native total mismatch")
 manifest=strict(files["dataset-manifest.json"]);fields(manifest,"schema batch inputs");need(manifest["schema"]=="stackweft.bulk-files.v1" and ident(manifest["batch"]) and type(manifest["inputs"])is list,"unsupported source manifest")
 expected=[];seen_models=set()
 for m in manifest["inputs"]:
  fields(m,"model version model_pin files");k=m["model"];need(k in models and k not in seen_models and m["version"]==models[k][0]["version"] and m["model_pin"]==models[k][0]["model_pin"],"source model binding mismatch");seen_models.add(k)
  need(type(m["files"])is list and len(m["files"])>0,"empty source roster")
  for f in m["files"]:
   fields(f,"name format sha256");need(name(f["name"]) and f["format"] in ("native-json","weightvault-csv"),"source descriptor invalid");expected.append((k,f["name"],pin(f["sha256"])))
 need(seen_models==set(models) and type(native["datasets"])is list and 1<=len(expected)==len(native["datasets"])<=100,"source roster mismatch")
 inner=unpack(files["aligned-results.zip"]);needed={"manifest.json"}|{f"dataset-{i:03d}.{ext}" for i in range(1,len(expected)+1) for ext in ("csv","jsonl")};need(set(inner)==needed,"aligned bundle member set mismatch")
 im=strict(inner["manifest.json"]);fields(im,"schema result_sha256 manifest_sha256 rows datasets");need(im["schema"]=="stackweft.bulk-result-bundle.v1" and im["result_sha256"]==r["native_result_sha256"] and im["manifest_sha256"]==r["manifest_sha256"] and natural(im["rows"]) and im["rows"]==r["rows"] and type(im["datasets"])is list and len(im["datasets"])==len(expected),"aligned manifest binding mismatch")
 datasets={};ordered=[]
 for idx,(e,f,desc) in enumerate(zip(expected,native["datasets"],im["datasets"]),1):
  fields(f,"model name rows sha256");need((f["model"],f["name"],f["sha256"])==e and natural(f["rows"]) and f["name"] not in datasets,"source range mismatch")
  m,kind,values=models[f["model"]];start=offset[f["model"]];end=start+f["rows"];need(end<=len(values),"source range exceeds native rows")
  rows=values[start:end];offset[f["model"]]=end
  cn=f"dataset-{idx:03d}.csv";jn=f"dataset-{idx:03d}.jsonl";cb=csv_content(rows,kind);jb=("".join(compact(x)+"\n" for x in rows)).encode()
  wanted={"source_name":f["name"],"source_sha256":f["sha256"],"model":m["model"],"version":m["version"],"model_pin":m["model_pin"],"first_model_row":start+1,"rows":len(rows),"csv":cn,"jsonl":jn,"csv_sha256":digest(cb),"jsonl_sha256":digest(jb)}
  need(enc(desc)==enc(wanted) and type(desc.get("rows"))is int and type(desc.get("first_model_row"))is int and inner[cn]==cb and inner[jn]==jb,"aligned row or provenance mismatch")
  datasets[f["name"]]={"descriptor":wanted,"kind":kind,"rows":rows};ordered.append(f["name"])
 need(all(offset[k]==len(v[2]) for k,v in models.items()),"native row coverage incomplete")
 return {"pin":digest_pin,"receipt":r,"datasets":datasets,"ordered":ordered}
def summary(packet):
 return {"schema":"stackweft.recipient-overview.v1","delivery_sha256":packet["pin"],"rows":packet["receipt"]["rows"],"datasets":[packet["datasets"][k]["descriptor"] for k in packet["ordered"]],"credit":CREDIT}
def scoped(packet,source,first,last):
 d=packet["datasets"].get(source);need(d is not None and natural(first) and natural(last) and first<=last<=len(d["rows"]) and last-first+1<=MAX_SELECTED,"invalid source row window")
 desc=d["descriptor"];return [{"source_name":source,"source_sha256":desc["source_sha256"],"source_row":i,"model_row":desc["first_model_row"]+i-1,"model":desc["model"],"version":desc["version"],"model_pin":desc["model_pin"],"result":d["rows"][i-1]} for i in range(first,last+1)]
def selection(packet,spec):
 fields(spec,"schema delivery_sha256 items");need(spec["schema"]=="stackweft.recipient-selection.v1" and spec["delivery_sha256"]==packet["pin"] and type(spec["items"])is list and 1<=len(spec["items"])<=100,"selection binding invalid")
 seen=set();rows=[]
 for item in spec["items"]:
  fields(item,"source_name first last tag");need(item["tag"] in TAGS,"explicit review tag invalid")
  for row in scoped(packet,item["source_name"],item["first"],item["last"]):
   key=(row["source_name"],row["source_row"]);need(key not in seen and len(rows)<MAX_SELECTED,"overlapping or oversized selection");seen.add(key);rows.append({**row,"tag":item["tag"]})
 order={v:i for i,v in enumerate(packet["ordered"])};rows.sort(key=lambda r:(order[r["source_name"]],r["source_row"]));return rows
def safe_output(p,b):
 p=Path(p);need(not p.exists() and not p.is_symlink() and p.parent.is_dir() and not p.parent.is_symlink(),"fresh destination required")
 fd,tmp=tempfile.mkstemp(prefix=".recipient-",dir=p.parent)
 try:
  with os.fdopen(fd,"wb")as f:f.write(b);f.flush();os.fsync(f.fileno())
  need(read(tmp)==b,"staged bytes mismatch");os.link(tmp,p)
 finally:os.unlink(tmp)
def build_review(packet,specraw,selection_pin):
 need(digest(specraw)==pin(selection_pin),"independent selection SHA-256 mismatch");spec=strict(specraw);rows=selection(packet,spec)
 csvbuf=io.StringIO(newline="");w=csv.writer(csvbuf,lineterminator="\n");w.writerow(["source_name","source_sha256","source_row","model_row","model","version","model_pin","tag","result_json"])
 for r in rows:w.writerow([r[k] for k in ("source_name","source_sha256","source_row","model_row","model","version","model_pin","tag")]+[compact(r["result"])])
 receipt={"schema":"stackweft.recipient-review.v1","delivery_sha256":packet["pin"],"selection_sha256":selection_pin,"source_rows":packet["receipt"]["rows"],"selected_rows":len(rows),"tags":{k:sum(r["tag"]==k for r in rows)for k in sorted(TAGS)},"credit":CREDIT}
 h=lambda x:html.escape(str(x),quote=True)
 page="<!doctype html><html lang='en'><meta charset='utf-8'><title>LocalBatch recipient review</title><h1>LocalBatch recipient review</h1><p>Selected output rows: "+str(len(rows))+" / "+str(receipt["source_rows"])+"</p><p>Manually supplied tags; not model approval or accuracy.</p><p>Delivery SHA-256: "+h(packet["pin"])+"</p><table><thead><tr><th>Source</th><th>Row</th><th>Model version</th><th>Tag</th><th>Result</th></tr></thead><tbody>"+''.join("<tr><td>"+h(r["source_name"])+"</td><td>"+str(r["source_row"])+"</td><td>"+h(r["model"]+" / "+r["version"])+"</td><td>"+h(r["tag"])+"</td><td><code>"+h(compact(r["result"]))+"</code></td></tr>" for r in rows)+"</tbody></table><p>"+h(CREDIT)+"</p></html>\n"
 files={"selection.json":specraw,"receipt.json":enc(receipt),"rows.jsonl":("".join(compact(r)+"\n" for r in rows)).encode(),"rows.csv":csvbuf.getvalue().encode(),"review.html":page.encode()}
 files["SHA256SUMS"]=sums(files);buf=io.BytesIO()
 with zipfile.ZipFile(buf,"w")as z:
  for k,b in sorted(files.items()):
   i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return buf.getvalue(),receipt
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="command",required=True)
 for command in ("summary","rows","prepare","export","verify"):
  a=s.add_parser(command);a.add_argument("packet",type=Path);a.add_argument("--pin",required=True)
  if command=="rows":a.add_argument("source");a.add_argument("first",type=int);a.add_argument("last",type=int)
  if command=="prepare":a.add_argument("output",type=Path);a.add_argument("--pick",action="append",required=True,help="source_name:first:last:reviewed|flagged|deferred")
  if command in ("export","verify"):a.add_argument("selection",type=Path);a.add_argument("--selection-pin",required=True);a.add_argument("output" if command=="export" else "bundle",type=Path)
 a=p.parse_args()
 try:
  q=load_packet(a.packet,a.pin)
  if a.command=="summary":out=summary(q)
  elif a.command=="rows":out={"delivery_sha256":q["pin"],"rows":scoped(q,a.source,a.first,a.last)}
  elif a.command=="prepare":
   items=[]
   for v in a.pick:
    source,first,last,tag=v.split(":");items.append({"source_name":source,"first":int(first),"last":int(last),"tag":tag})
   spec={"schema":"stackweft.recipient-selection.v1","delivery_sha256":q["pin"],"items":items};rows=selection(q,spec);b=enc(spec);safe_output(a.output,b);out={"selection_sha256":digest(b),"selected_rows":len(rows)}
  else:
   b,r=build_review(q,read(a.selection,100000),a.selection_pin)
   if a.command=="export":safe_output(a.output,b)
   else:need(read(a.bundle)==b,"review bundle differs from exact selected evidence")
   out=r|{"bundle_sha256":digest(b),"bytes":len(b),"verified":a.command=="verify"}
  sys.stdout.buffer.write(enc(out));return 0
 except (OSError,ValueError,KeyError,TypeError,OverflowError,UnicodeError,zipfile.BadZipFile,RuntimeError)as e:p.exit(2,str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
