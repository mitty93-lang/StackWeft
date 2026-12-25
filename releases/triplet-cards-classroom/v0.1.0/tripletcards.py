"""Fictional symbolic triplet windows and multiplicity arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.tripletcards.lesson.v1"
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
FRAGMENT_SHA="a8bd4002f6a0e3d99374c690c8c7431c1f5380847099533ff1c5b548cd23d112"
def grams(x):
    x=' '+x+' '
    return set(x[i:i+3] for i in range(len(x)-2))
def source():
    p=Path(__file__).resolve().parent/"upstream"/"triplet-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native triplet mismatch")
def card(s):
    padded=" "+s+" ";ordered=[padded[i:i+3]for i in range(max(0,len(padded)-2))]
    native=grams(s);freq={k:ordered.count(k)for k in sorted(native)}
    if set(ordered)!=native or sum(freq.values())!=len(s):raise ArithmeticError("triplet count mismatch")
    return dict(row=s,padded=padded,windows=[dict(position=i+1,triplet=w)for i,w in enumerate(ordered)],frequency=freq,window_count=len(ordered),distinct_count=len(native),repeated_occurrences=len(ordered)-len(native))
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
        fields(c,"id row");k,s=c["id"],c["row"]
        if not ident(k) or k in seen or type(s) is not str or len(s)>24 or any(x not in "AB01" for x in s):raise ValueError("unique ID and 0-24 fixed invented A/B/0/1 characters")
        seen.add(k);out.append(dict(id=k,**card(s)))
    return {"schema":"stackweft.tripletcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Pad each invented row with one blank at either end, then slide a three-position window one position at a time. In JSON depictions a blank is a literal space. List each window's one-based start on the padded row, count the multiplicity of each distinct triplet, and count repeated occurrences beyond the first."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": row "+json.dumps(row["row"])+"; padded row ____; ordered triplets ____; frequencies ____; total/distinct/repeated ____")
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
        print("TripletCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
