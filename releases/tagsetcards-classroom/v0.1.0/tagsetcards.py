"""Fictional notation label shapes and set arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.tagsetcards.lesson.v1"
MAX_PACKET=8*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2)+"\n").encode()
def pairs(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError("duplicate field")
        d[k]=v
    return d
def fields(o,keys):
    if type(o) is not dict or set(o)!=set(keys.split()):raise ValueError("unexpected fields")
def ident(v):return type(v) is str and re.fullmatch("[a-z][a-z0-9-]{0,31}",v) is not None
def read(p,limit):
    p=Path(p)
    if p.is_symlink() or not p.is_file():raise ValueError("regular local file required")
    with p.open("rb") as f:b=f.read(limit+1)
    if len(b)>limit:raise ValueError("file too large")
    return b
FRAGMENT_SHA="6d5cbdc810144ff05fba61979f31323644927ce9181c28298f210f371306f37f"
def bounded(s,n):
    if not isinstance(s,str) or not 1<=len(s)<=n or not s.strip() or any(ord(c)<32 and c not in "\t\n" for c in s):
        raise ValueError("invalid title, note or tag length")
    return s.strip()

def tag(s):
    v=bounded(s,40).casefold()
    if not re.fullmatch(r"[a-z0-9]+(?:[- ][a-z0-9]+)*",v):
        raise ValueError("tags must be letters, numbers, spaces or hyphens")
    return v

def source():
    p=Path(__file__).resolve().parent/"upstream"/"tag-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native label notation mismatch")
def inspect(marks):
    rows=[];counts={}
    for i,m in enumerate(marks,1):
        try:k=tag(m)
        except ValueError:k=None
        if k is not None:counts[k]=counts.get(k,0)+1
        rows.append(dict(position=i,mark=m,canonical=k))
    return dict(marks=rows,distinct=sorted(counts),duplicate_keys=sorted(k for k,v in counts.items()if v>1),invalid_positions=[r["position"]for r in rows if r["canonical"] is None])
def evaluate(raw):
    source()
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cards");title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    cs=o["cards"]
    if type(cs) is not list or not 1<=len(cs)<=32:raise ValueError("1-32 cards")
    out=[];seen=set()
    for c in cs:
        fields(c,"id left right");k,l,r=c["id"],c["left"],c["right"]
        if not ident(k) or k in seen or any(type(v) is not list or len(v)>12 or any(type(m) is not str or len(m)>16 or any(q not in "ABab01 -" for q in m) for m in v) for v in (l,r)):raise ValueError("unique ID; two sets of up to 12 fictional marks, 0-16 permitted characters")
        seen.add(k);a,b=inspect(l),inspect(r);x,y=set(a["distinct"]),set(b["distinct"])
        out.append(dict(id=k,left=a,right=b,intersection=sorted(x&y),left_only=sorted(x-y),right_only=sorted(y-x),union=sorted(x|y)))
    return {"schema":"stackweft.tagsetcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Trim outer spaces, fold A/B to lower case and accept only nonempty alphanumeric groups separated by exactly one space or hyphen. For each row mark invalid positions, canonical tags and duplicates. Compare the sets of accepted tags: intersection, left only, right only and union."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": left "+json.dumps([v["mark"]for v in row["left"]["marks"]])+"; right "+json.dumps([v["mark"]for v in row["right"]["marks"]])+"; canonical ____; invalid ____; duplicates ____; intersection ____; exclusive ____; union ____")
        a.append(json.dumps(row,sort_keys=True))
    files={"lesson.json":raw,"report.json":enc(r),"worksheet.txt":("\n".join(q)+"\n").encode(),"answer-key.txt":("\n".join(a)+"\n").encode()}
    files["manifest.json"]=enc({"files":{k:sha(v) for k,v in sorted(files.items())}})
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        for k,v in sorted(files.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    packet=out.getvalue()
    if len(packet)>MAX_PACKET:raise ValueError("packet exceeds shared 8 MiB bound")
    return packet
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    b=s.add_parser("build");b.add_argument("source");b.add_argument("packet",type=Path)
    v=s.add_parser("verify");v.add_argument("source");v.add_argument("packet",type=Path);v.add_argument("pin")
    a=p.parse_args()
    try:
        packet=bundle(read(a.source,65536))
        if a.cmd=="build":
            if a.packet.suffix.lower()!=".zip":raise ValueError("ZIP output required")
            with a.packet.open("xb") as f:f.write(packet)
            print(sha(packet))
        else:
            existing=read(a.packet,MAX_PACKET)
            if sha(existing)!=a.pin or existing!=packet:raise ValueError("exact replay mismatch")
            print("Verified",a.pin)
        return 0
    except (ValueError,TypeError,KeyError,OSError,ArithmeticError,RecursionError) as e:
        print("TagSetCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
