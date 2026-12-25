"""Fictional classroom Boolean conjunction and disjunction truth tables."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from classroom_branches import branches,lex
from itertools import product
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.logiccards.lesson.v1"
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
def expression(s,symbols):
    if type(s) is not str or len(s)>120 or not s or re.fullmatch(r"[A-Z ()]+",s) is None:raise ValueError("fictional uppercase symbols, AND, OR and parentheses only")
    ts=lex(s)
    if any(x not in set(symbols)|{"AND","OR","(",")"} for x in ts) or len(ts)>40:raise ValueError("undeclared symbol or excessive expression")
    return branches(s,set(symbols),set())
def evaluate(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cases")
    title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    if type(o["cases"]) is not list or not 1<=len(o["cases"])<=24:raise ValueError("1-24 cases required")
    seen=set();cases=[]
    for c in o["cases"]:
        fields(c,"id symbols left right");k,s=c["id"],c["symbols"]
        if not ident(k) or k in seen or type(s) is not list or not 1<=len(s)<=4 or any(type(v) is not str or v not in ("A","B","C","D") for v in s) or len(set(s))!=len(s):raise ValueError("unique id and 1-4 distinct fictional symbols A-D")
        seen.add(k);l=expression(c["left"],s);r=expression(c["right"],s)
        table=[]
        for values in product((0,1),repeat=len(s)):
            true={k for k,v in zip(s,values) if v}
            table.append({"values":list(values),"left":int(any(set(b)<=true for b in l)),"right":int(any(set(b)<=true for b in r))})
        cases.append({"id":k,"symbols":s,"left":c["left"],"right":c["right"],"left_branches":l,"right_branches":r,"table":table,"equivalent":all(x["left"]==x["right"] for x in table)})
    return {"schema":"stackweft.logiccards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"cases":cases}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each expression pair, complete the truth table with 0 or 1 for each expression; decide whether their tables agree. AND binds tighter than OR unless parentheses change grouping."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cases"]:
        q.extend([row["id"]+": "+row["left"]+"   versus   "+row["right"],"Symbol order: "+str(row["symbols"])])
        for x in row["table"]:q.append(str(x["values"])+" | left ____ right ____")
        a.append(row["id"]+" branches left="+str(row["left_branches"])+" right="+str(row["right_branches"])+" equivalent="+str(row["equivalent"]))
        for x in row["table"]:a.append(str(x))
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
        print("LogicCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
