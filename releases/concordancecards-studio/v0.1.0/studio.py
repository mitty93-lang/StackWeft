"""ConcordanceCards: fictional reading vocabulary search lessons."""
import argparse,hashlib,html,io,json,os,re,sys,tempfile,zipfile
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN="0a47eec97c57435d19835c96b0980ee463f343b26d477287bd05608a933ff4d9"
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
def label(x,n):
 if type(x)is not str or not 1<=len(x)<=n or not x.isprintable() or x!=x.strip():raise ValueError("invalid invented text")
 return x
def native():
 d=ROOT/"upstream";m=d/"SHA256SUMS"
 if d.is_symlink() or m.is_symlink() or not m.is_file() or sha(m.read_bytes())!=PIN:raise ValueError("source manifest mismatch")
 for line in m.read_text().splitlines():
  h,n=line.split("  ",1);p=d/n
  if Path(n).name!=n or p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=h:raise ValueError("native source mismatch")
native();sys.path.insert(0,str(ROOT/"upstream"));import lexweft
def classify(tokens,query):
 c=Counter(tokens);q=Counter(query)
 pos={w:[i+1 for i,v in enumerate(tokens) if w==v] for w in q}
 starts=[i+1 for i in range(len(tokens)-len(query)+1) if tokens[i:i+len(query)]==query]
 return {"any":any(c[w] for w in q),"all":all(c[w]>=n for w,n in q.items()),"phrase":bool(starts),"positions":pos,"phrase_starts":starts}
def analyze(raw):
 native();x=dec(raw);fields(x,"title passages queries");title=label(x["title"],120)
 groups=[]
 for key,field,limit,n in [("passages","text",24,400),("queries","query",16,100)]:
  if type(x[key])is not list or not 1<=len(x[key])<=limit:raise ValueError("invalid lesson roster size")
  seen=set();r=[]
  for item in x[key]:
   fields(item,"id "+field);i=ident(item["id"]);v=label(item[field],n);t=lexweft.tokens(v)
   if i in seen or not t or len(t)>100:raise ValueError("duplicate ID or empty/overbound native token sequence")
   seen.add(i);r.append({"id":i,field:v,"tokens":t})
  groups.append(r)
 ps,qs=groups;results=[]
 for q in qs:
  rows=[{"passage":p["id"],**classify(p["tokens"],q["tokens"])} for p in ps]
  results.append({"query":q["id"],"rows":rows,"any_matches":[r["passage"] for r in rows if r["any"]],"all_matches":[r["passage"] for r in rows if r["all"]],"phrase_matches":[r["passage"] for r in rows if r["phrase"]]})
 return {"schema":"concordancecards.report.v1","credit":CREDIT,"source_sha256":sha(raw),"native_manifest":PIN,"title":title,"passages":ps,"queries":qs,"results":results}
def page(title,body):
 return ('<!doctype html><html lang="en"><meta charset="utf-8"><title>'+html.escape(title)+'</title><main><h1>'+html.escape(title)+'</h1><p>'+CREDIT+'</p>'+body+'</main></html>\n').encode()
def evaluate(raw):
 r=analyze(raw);e=html.escape
 lesson="<p>Invented lexical-search exercise. After the original tokenizer omits stopwords, compare any token, all token multiplicities and contiguous token phrase. Positions are one-based normalized-token positions, never source character offsets.</p><h2>Passages</h2>"+''.join('<article><h3>'+p["id"]+'</h3><p>'+e(p["text"])+'</p></article>' for p in r["passages"])
 worksheet=lesson+"<h2>Queries</h2>"+''.join('<h3>'+q["id"]+": "+e(q["query"])+'</h3><p>Any matches ____; all matches ____; phrase matches ____; first phrase starts ____</p>' for q in r["queries"])
 answer="<h2>Normalized passage tokens</h2>"+''.join('<p>'+p["id"]+": "+e(" | ".join(p["tokens"]))+'</p>' for p in r["passages"])
 for q,v in zip(r["queries"],r["results"]):
  answer+="<h2>"+q["id"]+": "+e(" | ".join(q["tokens"]))+"</h2><table><caption>Matching modes and positions</caption><thead><tr><th scope=\"col\">Passage</th><th scope=\"col\">Any</th><th scope=\"col\">All</th><th scope=\"col\">Phrase</th><th scope=\"col\">Phrase starts</th><th scope=\"col\">Query token positions</th></tr></thead><tbody>"
  for row in v["rows"]:
   answer+='<tr><th scope="row">'+row["passage"]+'</th>'+''.join('<td>'+e(str(row[k]))+'</td>' for k in ("any","all","phrase","phrase_starts","positions"))+'</tr>'
  answer+="</tbody></table>"
 return {"source.json":raw,"report.json":enc(r),"worksheet.html":page(r["title"],worksheet),"answer-key.html":page("Answer key: "+r["title"],answer)}
def packet(raw):
 out=evaluate(raw);out["manifest.json"]=enc({"schema":"concordancecards.files.v1","files":{k:sha(v) for k,v in sorted(out.items())}})
 b=io.BytesIO()
 with zipfile.ZipFile(b,"w") as z:
  for k,v in sorted(out.items()):
   i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return b.getvalue()
def read(p,limit):
 p=Path(p)
 if p.is_symlink() or not p.is_file():raise ValueError("regular local source required")
 with p.open("rb") as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError("source bound")
 return b
def write(p,b):
 p=Path(p)
 if p.exists() or p.is_symlink() or not p.parent.is_dir():raise ValueError("fresh output required")
 with tempfile.TemporaryDirectory(dir=p.parent) as d:
  t=Path(d)/"packet";t.write_bytes(b);t.chmod(0o600);os.link(t,p)
def main():
 a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest="cmd",required=True)
 for k,ns in [("review",["source"]),("build",["source","output"]),("verify",["source","packet"])]:
  p=s.add_parser(k)
  for n in ns:p.add_argument(n)
 z=a.parse_args()
 try:
  raw=read(z.source,40000)
  if z.cmd=="review":print(enc(analyze(raw)).decode(),end="")
  else:
   b=packet(raw)
   if z.cmd=="build":write(z.output,b)
   elif b!=read(z.packet,4000000):raise ValueError("packet differs from source replay")
   print(enc({"sha256":sha(b),"bytes":len(b)}).decode(),end="")
  return 0
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,RecursionError) as e:a.exit(2,"Held: "+str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
