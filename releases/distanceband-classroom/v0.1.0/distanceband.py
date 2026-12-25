"""Fictional dyadic number-line distance and inclusive band boundary arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.distanceband.lesson.v1"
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
FRAGMENT_SHA="3d648bcf11b35e2ec20f93f3d93598e91dfab4413237580625cec33e74a153b2"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"distance-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native arithmetic fragment mismatch")
def native_distance(a,p,tol):
    err=round(abs(p-a),12);success=err<=tol
    return err,success
def value(v,limit):
    if type(v) is int:x=F(v)
    elif type(v) is str and re.fullmatch(r"-?[0-9]{1,2}(?:/[1248])?",v):x=F(v)
    else:raise ValueError("dyadic rational required, denominator 1/2/4/8")
    if abs(x)>limit:raise ValueError("out of range")
    return x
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
        fields(c,"id center radius probe");k=c["id"]
        if not ident(k) or k in seen:raise ValueError("unique id")
        seen.add(k);a,t,p=value(c["center"],20),value(c["radius"],8),value(c["probe"],20)
        if t<0:raise ValueError("nonnegative radius")
        d=p-a;err,ok=native_distance(a,p,t)
        if err!=abs(d) or ok!=(a-t<=p<=a+t):raise ArithmeticError("native endpoint disagreement")
        out.append({"id":k,"center":str(a),"radius":str(t),"probe":str(p),"lower":str(a-t),"upper":str(a+t),"signed_displacement":str(d),"distance":str(err),"classification":"inside" if err<t else "boundary" if err==t else "outside","inclusive":ok})
    return {"schema":"stackweft.distanceband.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented dyadic center, radius and probe, calculate lower/upper endpoints, signed displacement and absolute distance. Classify inside, boundary or outside and inclusive membership."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": center "+row["center"]+"; radius "+row["radius"]+"; probe "+row["probe"]+"; endpoints ____; signed displacement ____; distance ____; classification ____; inclusive ____")
        a.append(str(row))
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
        print("DistanceBand:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
