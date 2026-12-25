"""Fictional base-60 number notation."""
import argparse,hashlib,io,json,re,sys,zipfile
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.sixtyplace.lesson.v1"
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
FRAGMENT_SHA="f3b79368efb57f869e3c2c7e6ac2ad9a5c3ae688cc80373e58955f9a7dd04885"
def source():
    raw=read(Path(__file__).resolve().parent/"upstream"/"notation-fragment.txt",140)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native notation expression mismatch")
def notation(s):
    return f'{s//3600:02}:{s//60%60:02}:{s%60:02}'
def terms(n):
    high,middle,low=map(int,notation(n).split(":"))
    return dict(notation=notation(n),digits=[high,middle,low],place_values=[3600*high,60*middle,low],reconstructed=3600*high+60*middle+low)
def card(n):
    p=terms(n);q=terms(n+1)
    return dict(number=n,current=p,successor=q,successor_number=n+1,changed_places=[i+1 for i,(a,b) in enumerate(zip(p["digits"],q["digits"]))if a!=b],low_carry=p["digits"][-1]==59,middle_carry=p["digits"][-1]==59 and p["digits"][1]==59)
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
        fields(c,"id number");k,n=c["id"],c["number"]
        if not ident(k) or k in seen or type(n)is not int or not 0<=n<=43199:raise ValueError("unique id; invented integer 0..43199")
        seen.add(k);out.append(dict(id=k,**card(n)))
    return {"schema":"stackweft.sixtyplace.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Write each invented nonnegative number in three base-60 places (3600, 60, 1). Write each digit and weighted place value, reconstruct the decimal number, add one and write the next notation. Mark which places change and whether carries occur. Colons are digit separators, not an actual time reading."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": decimal "+str(row["number"])+"; place digits/notation ____; place values and reconstruction ____; successor digits/notation/value ____; changed places and carries ____")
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
        print("SixtyPlaceCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
