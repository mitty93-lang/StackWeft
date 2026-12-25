"""Fictional line-card token shapes and fixed omission arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from upstream.token_arithmetic import TOKEN,STOP,clean
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.tokenpattern.lesson.v1"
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
def evaluate(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cards");title=o["title"]
    if o["schema"]!=SCHEMA or type(title)is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    cs=o["cards"]
    if type(cs)is not list or not 1<=len(cs)<=32:raise ValueError("1-32 cards")
    rows=[];seen=set()
    for c in cs:
        fields(c,"id line");k,t=c["id"],c["line"]
        if not ident(k) or k in seen or type(t)is not str or len(t)>64 or (t and (not t.isascii() or not t.isprintable())) or ":" in t or "/" in t:raise ValueError("unique id and fictional ASCII line 0-64 without colon/slash")
        seen.add(k);omitted=t.lstrip().startswith(".. ");details=[]
        for m in TOKEN.finditer(t.casefold()):
            label=m.group();reason="line-marker" if omitted else "fixed-word" if label in STOP else "fixed-prefix" if label.startswith("plot_") else "retained"
            details.append({"token":label,"start":m.start()+1,"end":m.end(),"reason":reason})
        retained=[x["token"]for x in details if x["reason"]=="retained"]
        if retained!=clean(t):raise ArithmeticError("native token arithmetic disagreement")
        rows.append({"id":k,"line_omitted":omitted,"tokens":details,"retained":retained,"retained_count":len(retained),"omitted_count":len(details)-len(retained)})
    return {"schema":"stackweft.tokenpattern.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"cards":rows}
def bundle(raw):
    r=evaluate(raw);o=json.loads(raw);q=[r["title"],CREDIT,"","For each invented line card, decide whether its initial double-dot marker omits the line. Otherwise find token-shaped spans and determine which fixed exclusions apply. Count retained and omitted tokens."]
    a=[r["title"]+" - answer key",CREDIT]
    for c,row in zip(o["cards"],r["cards"]):
        q.append(c["id"]+": "+json.dumps(c["line"],ensure_ascii=True)+"; line omitted ____; token spans ____; retained ____; reasons ____")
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
        print("TokenPattern:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
