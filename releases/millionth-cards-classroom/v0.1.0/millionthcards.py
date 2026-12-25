"""Fictional decimal fraction millionth-place arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.millionthcards.lesson.v1"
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
from decimal import Decimal,localcontext
PINS={"scale-constant.txt":"e5c6cff972b3d80d0b32aefd65d8a9a4c01c3a8117348d87a7c407aa75d3e7d1","scale-expression.txt":"5f4f4b3f38167f177449538db48b633f2b48340e72372c20602f8219037eb722"}
SCALE=1000000
def source():
    for n,pin in PINS.items():
        raw=read(Path(__file__).resolve().parent/"upstream"/n,100)
        if sha(raw)!=pin or raw not in Path(__file__).read_bytes():raise ValueError("native scale arithmetic mismatch")
def card(s):
    with localcontext() as ctx:
        ctx.prec=40
        n=Decimal(s)
        scaled=n*SCALE
    z=F(scaled);lo=z.numerator//z.denominator;hi=-(-z.numerator//z.denominator)
    return dict(decimal=s,exact=str(F(n)),scaled_exact=str(z),is_integral=z.denominator==1,scaled_integer=lo if lo==hi else None,lower_integer=lo,upper_integer=hi,lower_value=str(F(lo,SCALE)),upper_value=str(F(hi,SCALE)),fraction_above_lower=str(z-lo))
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
        fields(c,"id decimals");k,v=c["id"],c["decimals"]
        if not ident(k) or k in seen or type(v) is not list or not 1<=len(v)<=12 or any(type(s) is not str or not re.fullmatch(r"-?(?:0|[1-9][0-9]?)(?:\.[0-9]{1,8})?",s)or abs(F(s))>12 for s in v):raise ValueError("unique id; 1-12 decimal strings, absolute <=12, at most eight decimal digits")
        seen.add(k);out.append(dict(id=k,decimals=[card(s)for s in v]))
    return {"schema":"stackweft.millionthcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":PINS,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented decimal card, multiply by 1,000,000 exactly. Say whether the scaled result is integral. If not, identify both neighboring integers, convert each back to a fraction of a million, and calculate the exact fractional distance above the lower integer. No rounding selection."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": decimals "+json.dumps([v["decimal"]for v in row["decimals"]])+"; scaled exact ____; integral ____; neighbor integers ____; neighbor fractions ____; fractional distance ____")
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
        print("MillionthCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
