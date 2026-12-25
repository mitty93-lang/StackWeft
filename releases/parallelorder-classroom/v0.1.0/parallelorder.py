"""Fictional parallel panel row order and exact cell comparison classroom worksheet."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from upstream.alignment_arithmetic import audit,LANG
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.parallelorder.lesson.v1"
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
PANELS="ABCDEF"
def edition(rows):
    if type(rows) is not list or not 1<=len(rows)<=16:raise ValueError("1-16 ordered rows")
    seen=set();native=[]
    for r in rows:
        fields(r,"id panels");k,p=r["id"],r["panels"]
        if type(k) is not int or not 1<=k<=99 or k in seen or type(p) is not list or len(p)!=6 or any(type(t) is not str or not 1<=len(t)<=48 or not t.strip() or not t.isprintable() for t in p):raise ValueError("unique row ID 1-99 and six nonempty printable fictional panel strings")
        seen.add(k);native.append({"id":k,"segments":dict(zip(LANG,p))})
    return audit(native)["rows"]
def evaluate(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title before after")
    title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    a,b=edition(o["before"]),edition(o["after"])
    ap={str(r["id"]):i for i,r in enumerate(o["before"],1)};bp={str(r["id"]):i for i,r in enumerate(o["after"],1)}
    if set(ap)!=set(bp):raise ValueError("both editions must contain the same row IDs")
    rows=[]
    for k in ap:
        changed=[letter for letter,slot in zip(PANELS,LANG) if a[k][slot]!=b[k][slot]]
        rows.append({"id":int(k),"before_position":ap[k],"after_position":bp[k],"moved":ap[k]!=bp[k],"changed_panels":changed})
    return {"schema":"stackweft.parallelorder.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"same_order":all(not r["moved"] for r in rows),"same_text_by_id":a==b,"rows":rows}
def bundle(raw):
    r=evaluate(raw);o=json.loads(raw);q=[r["title"],CREDIT,"","Match the fixed row numbers across editions. Record each original and revised ordinal position, then mark which of the six fictional panels changed their exact text."]
    for name in ("before","after"):
        q.append(name)
        for i,row in enumerate(o[name],1):q.append(str(i)+": row "+str(row["id"])+" "+json.dumps(row["panels"],ensure_ascii=True))
    q.append("Per-row moved? ____; changed panel letters ____")
    a=[r["title"]+" - answer key",CREDIT,"Entire row order equal: "+str(r["same_order"])+"; all text equal by row ID: "+str(r["same_text_by_id"])]
    for row in r["rows"]:a.append(str(row))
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
        print("ParallelOrder:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
