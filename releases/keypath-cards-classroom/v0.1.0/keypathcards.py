"""Fictional base and child label notation grouping."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.keypathcards.lesson.v1"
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
FRAGMENT_SHA="6d30bb4856deea571ea09c76ff3b1fa253a923f0b282bea83679d5e2b37e78bb"
ID=r'[A-Za-z][A-Za-z0-9-]*'
KEY=re.compile(r'^'+ID+r'(?:\.'+ID+r')?$')
def source():
    p=Path(__file__).resolve().parent/"upstream"/"key-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native label notation mismatch")
def classify(marks):
    entries=[];groups={};counts={}
    for i,m in enumerate(marks,1):
        if KEY.fullmatch(m):
            parts=m.split(".");base=parts[0];child=parts[1]if len(parts)==2 else None
            g=groups.setdefault(base,{"base_positions":[],"children":{}})
            if child is None:g["base_positions"].append(i)
            else:g["children"].setdefault(child,[]).append(i)
            counts[m]=counts.get(m,0)+1
            entries.append(dict(position=i,mark=m,shape="base" if child is None else "child",base=base,child=child))
        else:entries.append(dict(position=i,mark=m,shape="other",base=None,child=None))
    return dict(entries=entries,groups=groups,duplicate_marks=sorted(k for k,v in counts.items()if v>1),other_positions=[v["position"]for v in entries if v["shape"]=="other"])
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
        if not ident(k) or k in seen or type(s) is not list or len(s)>12 or any(type(m) is not str or len(m)>14 or any(q not in "ABab01.-" for q in m)for m in s):raise ValueError("unique id and 0-12 marks, each 0-14 fixed alphabet characters")
        seen.add(k);out.append(dict(id=k,**classify(s)))
    return {"schema":"stackweft.keypathcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","Each part begins with A/B/a/b and then zero or more permitted letters, digits or hyphens. A mark is one part, or two parts separated by one dot. Label other if neither. Group valid marks by first part, show child and base one-based positions, duplicates and other positions. Case matters."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": "+json.dumps([x["mark"]for x in row["entries"]])+"; shape ____; groups ____; duplicates ____; other positions ____")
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
        print("KeyPathCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
