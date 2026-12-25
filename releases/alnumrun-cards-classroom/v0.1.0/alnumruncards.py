"""Fictional alternating letter and digit runs."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.alnumruncards.lesson.v1"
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
FRAGMENT_SHA="f4c44d64970fd64cb541fc6f818a9197970db9e9b43da7509684ff76e418ecec"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"run-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native run notation mismatch")
def normalize(x):
    return ' '.join(re.findall(r'[a-z]+|[0-9]+',x.casefold(),re.ASCII))
def card(x):
    runs=[dict(start=m.start()+1,end=m.end(),literal=m.group(),kind="letters" if m.group()[0].isalpha()else "digits",normalized=m.group().lower())for m in re.finditer(r"[ABab]+|[01]+",x)]
    dropped=[i+1 for i,v in enumerate(x)if v not in "ABab01"]
    norm=normalize(x)
    if norm!=" ".join(v["normalized"]for v in runs):raise ArithmeticError("native run mismatch")
    counts={"letters":sum(v["kind"]=="letters"for v in runs),"digits":sum(v["kind"]=="digits"for v in runs)}
    return dict(row=x,runs=runs,separators=dropped,normalized=norm,counts=counts,run_count=len(runs),separator_count=len(dropped))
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
        fields(c,"id row");k,x=c["id"],c["row"]
        if not ident(k) or k in seen or type(x) is not str or len(x)>24 or any(s not in "ABab01 .,-"for s in x):raise ValueError("unique id and 0-24 fictional symbols")
        seen.add(k);out.append(dict(id=k,**card(x)))
    return {"schema":"stackweft.alnumruncards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Separate each invented row into maximal letter runs and maximal digit runs. A change between letter and digit starts a new run even without a separator. Mark one-based inclusive start/end positions, identify punctuation and spaces, fold A/B to lowercase and join retained runs with one space."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": "+json.dumps(row["row"])+"; runs/positions ____; separators ____; normalized text ____; counts ____")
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
        print("AlnumRunCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
