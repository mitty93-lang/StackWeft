"""Fictional zero/nonzero finite coordinate notation."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.coordinatecards.lesson.v1"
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
FRAGMENT_SHA="3aa986c485283a865b92043fa8044f51b0d34af2067f98210e7d2229543deef3"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"order-fragment.txt";raw=read(p,100)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native coordinate-order mismatch")
def ordered(prior,i,w):
    return prior<i<w
def card(row,proposed):
    w=len(row);expected=[[i,v]for i,v in enumerate(row)if v!=0]
    prior=-1;issues=[]
    for j,(i,v) in enumerate(proposed,1):
        reasons=[]
        if not 0<=i<w:reasons.append("outside")
        if not ordered(prior,i,w) and 0<=i<w:reasons.append("not_increasing")
        if v==0:reasons.append("zero_value")
        if reasons:issues.append(dict(position=j,reasons=reasons))
        prior=i
    recovered=None if issues else [0]*w
    if recovered is not None:
        for i,v in proposed:recovered[i]=v
    differing=None if recovered is None else [i for i,(a,b)in enumerate(zip(row,recovered))if a!=b]
    return dict(row=row,proposed=proposed,expected=expected,zero_indices=[i for i,v in enumerate(row)if v==0],nonzero_count=len(expected),sum_values=sum(row),issues=issues,recovered=recovered,differing_indices=differing,exact_match=recovered==row if recovered is not None else None)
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
        fields(c,"id row proposed");k,row,p=c["id"],c["row"],c["proposed"]
        if not ident(k) or k in seen or type(row) is not list or not 1<=len(row)<=8 or any(type(v) is not int or not 0<=v<=5 for v in row)or type(p) is not list or len(p)>8 or any(type(q) is not list or len(q)!=2 or type(q[0])is not int or not -1<=q[0]<=8 or type(q[1])is not int or not 0<=q[1]<=5 for q in p):raise ValueError("unique id, bounded invented row and proposed coordinate pairs")
        seen.add(k);out.append(dict(id=k,**card(row,p)))
    return {"schema":"stackweft.coordinatecards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Write only the nonzero values of each invented row as [zero-based index,value] pairs in increasing order. Check the proposed pairs for in-range positions, strictly increasing indices and nonzero values; if valid, reconstruct the row with zeros at omitted positions and identify differing indices."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": row "+str(row["row"])+"; proposed "+str(row["proposed"])+"; canonical pairs ____; zero indices ____; proposed errors ____; reconstruction/differences ____")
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
        print("CoordinateCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
