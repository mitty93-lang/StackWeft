"""PaperIndex Classroom: authored fictional paper-topic catalogue and review worksheet."""
import argparse,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN="939874e957ebefec006f9c938c5f800b2d7b6e3ae81c56e7e5ee6aec8d7fbdd6"
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
def unique(rows):
 d={}
 for k,v in rows:
  if k in d:raise ValueError("duplicate JSON key")
  d[k]=v
 return d
def dec(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite value")))
def fields(x,keys):
 if type(x)is not dict or set(x)!=set(keys.split()):raise ValueError("unexpected fields")
def ident(x):
 if type(x)is not str or not re.fullmatch("[a-z][a-z0-9-]{0,31}",x):raise ValueError("invalid identifier")
 return x
def label(x):
 if type(x)is not str or not 1<=len(x)<=100 or not x.isprintable() or x!=x.strip():raise ValueError("invalid fictional text")
 return x
def native():
 d=ROOT/"upstream";m=d/"SHA256SUMS"
 if d.is_symlink() or m.is_symlink() or not m.is_file() or sha(m.read_bytes())!=PIN:raise ValueError("native source manifest mismatch")
 for row in m.read_text().splitlines():
  h,n=row.split("  ",1);p=d/n
  if Path(n).name!=n or p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=h:raise ValueError("native source mismatch")
native();sys.path.insert(0,str(ROOT/"upstream"));import paperloom
def read(p,limit):
 p=Path(p)
 if p.is_symlink() or not p.is_file():raise ValueError("regular local input required")
 with p.open("rb") as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError("input exceeds bound")
 return b
def analyze(raw):
 native();x=dec(raw);fields(x,"title topics papers")
 title=label(x["title"]);topics={};papers={};groups={}
 if type(x["topics"])is not list or not 1<=len(x["topics"])<=20:raise ValueError("1–20 declared topics")
 for t in x["topics"]:
  fields(t,"id label");i=ident(t["id"])
  if i in topics:raise ValueError("duplicate topic")
  topics[i]=label(t["label"])
 if type(x["papers"])is not list or not 1<=len(x["papers"])<=60:raise ValueError("1–60 fictional papers")
 for r in x["papers"]:
  fields(r,"id title");i=ident(r["id"]);t=label(r["title"]);k=paperloom.titlekey(t)
  if i in papers or not k:raise ValueError("duplicate paper ID or empty normalized title")
  papers[i]={"id":i,"title":t,"tokens":list(k)};groups.setdefault(k,[]).append(i)
 collisions=[v for v in groups.values() if len(v)>1]
 report={"schema":"paperindex.review.v1","source_sha256":sha(raw),"native_manifest":PIN,"title":title,"topics":topics,"papers":list(papers.values()),"title_collisions":collisions}
 return report
def approved(raw,decision):
 r=analyze(raw);d=dec(decision);fields(d,"review_sha256 choices collisions")
 if d["review_sha256"]!=sha(enc(r)):raise ValueError("stale review digest")
 if type(d["choices"])is not dict or set(d["choices"])!={p["id"] for p in r["papers"]}:raise ValueError("every paper requires explicit decision")
 if type(d["collisions"])is not list or len(d["collisions"])!=len(r["title_collisions"]):raise ValueError("every title collision requires explicit disposition")
 for a,b in zip(d["collisions"],r["title_collisions"]):
  fields(a,"ids resolution")
  if a["ids"]!=b or a["resolution"]!="retain-separate":raise ValueError("collision not explicitly retained; revise source to remove a card")
  if any(d["choices"][i] is None for i in b):raise ValueError("retain-separate requires every member retained; revise source to remove a card")
 rows=[];omitted=[];index={k:[] for k in r["topics"]}
 for p in r["papers"]:
  i=p["id"];tags=d["choices"][i]
  if tags is None:omitted.append(i);continue
  if type(tags)is not list or not 1<=len(tags)<=len(index) or any(type(t)is not str or t not in index for t in tags) or len(set(tags))!=len(tags):raise ValueError("bad topic assignment; use null to omit")
  rows.append({"id":i,"title":p["title"],"topics":tags})
  for t in tags:index[t].append(i)
 result={"schema":"paperindex.edition.v1","credit":CREDIT,"source_sha256":sha(raw),"review_sha256":sha(enc(r)),"decision_sha256":sha(decision),"title":r["title"],"records":rows,"omitted":omitted,"topic_index":[{"id":k,"label":r["topics"][k],"records":index[k]} for k in index],"retained_title_collisions":r["title_collisions"]}
 e=html.escape
 page='<!doctype html><html lang="en"><meta charset="utf-8"><title>'+e(r["title"])+'</title><main><h1>'+e(r["title"])+'</h1><p>'+CREDIT+'</p><h2>Topic index</h2>'
 for t in result["topic_index"]:
  page+='<h3>'+e(t["label"])+'</h3><ul>'+''.join('<li><a href="#'+i+'">'+i+'</a></li>' for i in t["records"])+'</ul>'
 page+='<h2>Paper cards</h2>'+''.join('<article id="'+x["id"]+'"><h3>'+e(x["title"])+'</h3><p>'+e(", ".join(r["topics"][k] for k in x["topics"]))+'</p></article>'for x in rows)+'</main></html>\n'
 return {"source.json":raw,"review.json":enc(r),"decisions.json":decision,"edition.json":enc(result),"index.html":page.encode()}
def packet(raw,decision):
 out=approved(raw,decision);out["manifest.json"]=enc({"schema":"paperindex.files.v1","files":{k:sha(v) for k,v in sorted(out.items())}})
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w") as z:
  for k,v in sorted(out.items()):
   i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return b.getvalue()
def write(p,b):
 p=Path(p)
 if p.exists() or p.is_symlink() or not p.parent.is_dir():raise ValueError("fresh output required")
 with tempfile.TemporaryDirectory(dir=p.parent) as d:
  t=Path(d)/"packet";t.write_bytes(b);t.chmod(0o600);os.link(t,p)
def main():
 a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest="cmd",required=True)
 for k,ns in [("review",["source"]),("build",["source","decision","output"]),("verify",["source","decision","packet"])]:
  p=s.add_parser(k)
  for n in ns:p.add_argument(n)
 z=a.parse_args()
 try:
  raw=read(z.source,20000)
  if z.cmd=="review":print(enc(analyze(raw)).decode(),end="")
  else:
   b=packet(raw,read(z.decision,20000))
   if z.cmd=="build":write(z.output,b)
   elif b!=read(z.packet,1000000):raise ValueError("packet differs from source replay")
   print(enc({"sha256":sha(b),"bytes":len(b)}).decode(),end="")
  return 0
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,RecursionError) as e:a.exit(2,"Held: "+str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
