"""Fictional classroom sRGB channel arithmetic and relative luminance comparison."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from upstream.color_arithmetic import rgb,luminance
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.luminancecards.lesson.v1"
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
def relation(a,b):return "less" if a<b else "greater" if a>b else "equal"
def card(h):
    if type(h) is not str or re.fullmatch("#[0-9A-Fa-f]{6}",h) is None:raise ValueError("six-digit opaque sRGB hex required")
    channels=rgb(h);m=F(sum(channels),3)
    return {"hex":h,"rgb":list(channels),"channel_mean":str(m),"luminance_12dp":format(luminance(h),".12f")}
def evaluate(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title pairs")
    title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    ps=o["pairs"]
    if type(ps) is not list or not 1<=len(ps)<=32:raise ValueError("1-32 pairs required")
    seen=set();rows=[]
    for p in ps:
        fields(p,"id left right");k=p["id"]
        if not ident(k) or k in seen:raise ValueError("unique pair id required")
        seen.add(k);a,b=card(p["left"]),card(p["right"])
        rows.append({"id":k,"left":a,"right":b,"channel_mean_relation":relation(F(a["channel_mean"]),F(b["channel_mean"])),"luminance_12dp_relation":relation(F(a["luminance_12dp"]),F(b["luminance_12dp"]))})
    return {"schema":"stackweft.luminancecards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"pairs":rows}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented color-number pair compute RGB channel mean and relative luminance to 12 decimals. Compare left and right in each measure."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["pairs"]:
        q.append(row["id"]+": "+row["left"]["hex"]+" versus "+row["right"]["hex"]+"; channel means ____; luminances ____; relations ____")
        a.append(row["id"]+": left "+str(row["left"])+"; right "+str(row["right"])+"; channel relation "+row["channel_mean_relation"]+"; luminance relation "+row["luminance_12dp_relation"])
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
        print("LuminanceCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
