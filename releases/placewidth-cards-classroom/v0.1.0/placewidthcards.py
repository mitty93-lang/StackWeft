"""Fictional decimal place-width and boundary arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.placewidthcards.lesson.v1"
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
FRAGMENT_SHA="b662d3bce5368fe60aec6066725523e78b0dde149e9b4a3078a618e83b0c15a5"
def bucket(n):return str(len(str(n)))
def source():
    p=Path(__file__).resolve().parent/"upstream"/"width-fragment.txt";raw=read(p,100)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native width fragment mismatch")
def card(nums):
    entries=[];groups={str(i):[]for i in range(1,4)}
    for i,n in enumerate(nums,1):
        w=int(bucket(n));high=10**w-1;low=0 if w==1 else 10**(w-1)
        digits=[(n//10**k)%10 for k in range(w-1,-1,-1)];terms=[v*10**(w-1-j)for j,v in enumerate(digits)]
        if sum(terms)!=n:raise ArithmeticError("place value conservation mismatch")
        entries.append(dict(position=i,number=n,width=w,digits=digits,place_terms=terms,lower=low,upper=high,steps_to_next_width=high+1-n))
        groups[str(w)].append(i)
    return dict(entries=entries,groups=groups,counts={k:len(v)for k,v in groups.items()})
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
        fields(c,"id numbers");k,v=c["id"],c["numbers"]
        if not ident(k) or k in seen or type(v) is not list or len(v)>12 or any(type(n)is not int or not 0<=n<=999 for n in v):raise ValueError("unique ID and 0-12 invented integers 0..999")
        seen.add(k);out.append(dict(id=k,**card(v)))
    return {"schema":"stackweft.placewidthcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented nonnegative number, write its ordinary decimal digit count (zero has one), list its digits and place terms, the lowest/highest number of that width, and how many unit additions reach the next width. Group original positions by width and count each group."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": numbers "+str([v["number"]for v in row["entries"]])+"; widths ____; digits/terms ____; limits ____; additions to next width ____; group positions/counts ____")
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
        print("PlaceWidthCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
