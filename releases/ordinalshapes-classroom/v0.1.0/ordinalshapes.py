"""Fictional ordinal notation card shapes and numeric roles."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.ordinalshapes.lesson.v1"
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
FRAGMENT_SHA="b435cf3174c83a289fc9d0a2e3eeb2fb646c12ced4871167a8efac35c5f0f4dc"
WORD_ID = re.compile(r"[1-9][0-9]*$")
RANGE_ID = re.compile(r"([1-9][0-9]*)-([1-9][0-9]*)$")
EMPTY_ID = re.compile(r"([0-9]+)\.([1-9][0-9]*)$")
def source():
    p=Path(__file__).resolve().parent/"upstream"/"ordinal-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native notation mismatch")
def classify(s):
    if WORD_ID.fullmatch(s):
        return dict(shape="single",numbers=[int(s)],ordered=None)
    if (m:=RANGE_ID.fullmatch(s)):
        a,b=map(int,m.groups())
        return dict(shape="span",numbers=[a,b],ordered=a<b)
    if (m:=EMPTY_ID.fullmatch(s)):
        return dict(shape="subindex",numbers=list(map(int,m.groups())),ordered=None)
    return dict(shape="other",numbers=[],ordered=None)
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
        fields(c,"id marks");k,s=c["id"],c["marks"]
        if not ident(k) or k in seen or type(s) is not list or not 1<=len(s)<=12 or any(type(x) is not str or not 1<=len(x)<=8 or any(y not in "0123456789.-" for y in x) for x in s):raise ValueError("unique ID, 1-12 invented notation strings of 1-8 ASCII digits, dots or hyphens")
        seen.add(k);out.append(dict(id=k,marks=[dict(mark=m,**classify(m))for m in s]))
    return {"schema":"stackweft.ordinalshapes.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Classify each invented mark: single positive integer (no leading zeros), span of two such integers separated by a hyphen, subindex with a digit string then dot then positive integer (no leading zeros after dot), or other. Write component numbers and whether each span increases."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": "+", ".join(x["mark"]+" [shape ____; components ____; increasing if span ____]"for x in row["marks"]))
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
        print("OrdinalShapes:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
