"""Fictional offset ratio arithmetic on twentieth-part cards."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.offsetratiocards.lesson.v1"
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
import math
FRAGMENT_SHA="9f998bab4f75c35dc1bcfbed923d58935d80e7b2c1a689a735db358c6ea31bd2"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"ratio-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native offset ratio mismatch")
def native(x,y):
    return (y+.05)/(x+.05)
def card(a,b):
    lo,hi=sorted((a,b));x,y=F(lo,20),F(hi,20);v=(y+F(1,20))/(x+F(1,20))
    if not math.isclose(native(float(x),float(y)),float(v),rel_tol=1e-12,abs_tol=1e-12):raise ArithmeticError("native ratio mismatch")
    base=None if lo==0 else y/x
    return dict(first=a,second=b,lower=str(x),upper=str(y),plain_ratio=None if base is None else str(base),offset_ratio=str(v),plain_minus_offset=None if base is None else str(base-v),offset_minus_one=str(v-1))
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
        fields(c,"id pairs");k,v=c["id"],c["pairs"]
        if not ident(k) or k in seen or type(v) is not list or not 1<=len(v)<=12 or any(type(q) is not list or len(q)!=2 or any(type(z) is not int or not 0<=z<=20 for z in q)for q in v):raise ValueError("unique id and 1-12 pairs of integers 0..20")
        seen.add(k);out.append(dict(id=k,pairs=[card(*q)for q in v]))
    return {"schema":"stackweft.offsetratiocards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Each number card represents its printed numerator divided by 20. For each pair sort lower and upper values, calculate upper/lower (undefined when lower zero), then add 1/20 to both and calculate the new ratio. Calculate the plain minus offset difference if defined, and offset minus one. Work in exact fractions."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": pairs "+json.dumps([[v["first"],v["second"]]for v in row["pairs"]])+"; sorted fractions ____; plain ratio ____; offset ratio ____; difference ____; offset minus one ____")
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
        print("OffsetRatioCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
