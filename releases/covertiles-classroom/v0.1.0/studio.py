"""CoverTiles: invented finite tile sets and two authored rectangle unions."""
import argparse,hashlib,io,json,os,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
PIN="8f1d5f15c63fbcb02cb74e89a2f5cd55efb14540492c63813b0bde8d7de689ea"
FRAGMENT="4e6c05ed5b17184466e50dad806d2edcd78b0ec3053ec1b80ca647e6248faf11"
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SHADES={"red","blue","green","yellow","blank"}
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+"\n").encode()
def unique(rows):
 d={}
 for k,v in rows:
  if k in d:raise ValueError("duplicate JSON field")
  d[k]=v
 return d
def dec(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite value")))
def fields(x,keys):
 if type(x)is not dict or set(x)!=set(keys.split()):raise ValueError("unexpected fields")
def provenance():
 d=ROOT/"upstream";m=d/"SHA256SUMS"
 if d.is_symlink() or m.is_symlink() or not m.is_file() or sha(m.read_bytes())!=PIN:raise ValueError("original excerpt manifest mismatch")
 for row in m.read_text().splitlines():
  h,n=row.split("  ",1);p=d/n
  if Path(n).name!=n or p.is_symlink() or not p.is_file() or sha(p.read_bytes())!=h:raise ValueError("original excerpt mismatch")
 f=(d/"merge-fragment.txt").read_bytes()
 if sha(f)!=FRAGMENT or f not in Path(__file__).read_bytes():raise ValueError("exact elementary merge fragment not retained")
def rectangle_union(w,h,rects):
 if type(w)is not int or type(h)is not int or not 1<=w<=8 or not 1<=h<=8 or type(rects)is not list or not 0<=len(rects)<=16:raise ValueError("bounded classroom tile sets required")
 row_ranges={};cells=set()
 for r in rects:
  if type(r)is not list or len(r)!=4 or any(type(v)is not int for v in r):raise ValueError("integer rectangle bounds required")
  x0,y0,x1,y1=r
  if not 0<=x0<x1<=w or not 0<=y0<y1<=h:raise ValueError("rectangle outside grid or empty")
  for y in range(y0,y1):row_ranges.setdefault(y,[]).append((x0,x1))
 for y,ranges in row_ranges.items():
        merged=[]
        for a,b in sorted(ranges):
            if merged and a<=merged[-1][1]:merged[-1]=(merged[-1][0],max(b,merged[-1][1]))
            else:merged.append((a,b))
        for a,b in merged:
            cells.update((x,y) for x in range(a,b))
 return cells
def analyze(raw):
 provenance();x=dec(raw);fields(x,"title tiles before after");title=x["title"]
 if type(title)is not str or not 1<=len(title)<=100 or title!=title.strip() or not title.isprintable():raise ValueError("invalid invented title")
 tiles=x["tiles"]
 if type(tiles)is not list or not 1<=len(tiles)<=8 or type(tiles[0])is not list or not 1<=len(tiles[0])<=8:raise ValueError("1–8 tile rows and columns")
 w,h=len(tiles[0]),len(tiles)
 for row in tiles:
  if type(row)is not list or len(row)!=w or any(type(v)is not str or v not in SHADES for v in row):raise ValueError("rectangular invented named color tiles required")
 a=rectangle_union(w,h,x["before"]);b=rectangle_union(w,h,x["after"])
 universe={(i,j)for j in range(h)for i in range(w)}
 parts={"shared":a&b,"before-only":a-b,"after-only":b-a,"neither":universe-(a|b)}
 def sort(p):return [[i,j]for i,j in sorted(p,key=lambda q:(q[1],q[0]))]
 statuses=[[next(k for k,v in parts.items() if (i,j)in v)for i in range(w)]for j in range(h)]
 return {"schema":"covertiles.v1","credit":CREDIT,"title":title,"source_sha256":sha(raw),"excerpt_manifest":PIN,"tiles":tiles,"before":x["before"],"after":x["after"],"width":w,"height":h,"before_count":len(a),"after_count":len(b),"union_count":len(a|b),"parts":{k:{"count":len(v),"cells":sort(v),"blank_count":sum(tiles[j][i]=="blank" for i,j in v),"nonblank_count":sum(tiles[j][i]!="blank" for i,j in v)} for k,v in parts.items()},"statuses":statuses}
def evaluate(raw):
 r=analyze(raw);q=["# "+r["title"],CREDIT,"","Invented finite sets of tiles. Coordinates [left,top,right,bottom] are zero-based; right and bottom excluded. Count shared, before-only, after-only, neither and blank/nonblank memberships.",""]
 q.extend(" | ".join(row) for row in r["tiles"])
 q.extend(["","Before rectangles: "+json.dumps(r["before"]),"After rectangles: "+json.dumps(r["after"]),"","Shared ____; before-only ____; after-only ____; neither ____; union ____"])
 a=["# Answer key: "+r["title"],CREDIT,""]
 a.extend(" | ".join(row)for row in r["statuses"])
 a.extend(k+": "+json.dumps(v,sort_keys=True)for k,v in r["parts"].items());a.append("Union count: "+str(r["union_count"]))
 return {"source.json":raw,"report.json":enc(r),"worksheet.txt":("\n".join(q)+"\n").encode(),"answer-key.txt":("\n".join(a)+"\n").encode()}
def packet(raw):
 out=evaluate(raw);out["manifest.json"]=enc({"schema":"covertiles.files.v1","files":{k:sha(v)for k,v in sorted(out.items())}})
 zbuf=io.BytesIO()
 with zipfile.ZipFile(zbuf,"w")as z:
  for k,v in sorted(out.items()):
   i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100600<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return zbuf.getvalue()
def read(p,limit):
 p=Path(p)
 if p.is_symlink() or not p.is_file():raise ValueError("regular local source required")
 with p.open("rb")as f:b=f.read(limit+1)
 if len(b)>limit:raise ValueError("source bound")
 return b
def write(p,b):
 p=Path(p)
 if p.exists() or p.is_symlink() or not p.parent.is_dir():raise ValueError("fresh output required")
 with tempfile.TemporaryDirectory(dir=p.parent)as d:
  t=Path(d)/"packet";t.write_bytes(b);t.chmod(0o600);os.link(t,p)
def main():
 a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest="cmd",required=True)
 for k,ns in [("review",["source"]),("build",["source","output"]),("verify",["source","packet"])]:
  p=s.add_parser(k)
  for n in ns:p.add_argument(n)
 z=a.parse_args()
 try:
  raw=read(z.source,16000)
  if z.cmd=="review":print(enc(analyze(raw)).decode(),end="")
  else:
   b=packet(raw)
   if z.cmd=="build":write(z.output,b)
   elif b!=read(z.packet,1000000):raise ValueError("packet differs from source replay")
   print(enc({"sha256":sha(b),"bytes":len(b)}).decode(),end="")
  return 0
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,RecursionError)as e:a.exit(2,"Held: "+str(e)+"\n")
if __name__=="__main__":raise SystemExit(main())
