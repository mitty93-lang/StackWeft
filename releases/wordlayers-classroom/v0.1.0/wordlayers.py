"""Fictional nested text layers and explicit visible/all-text classroom word arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from upstream.word_arithmetic import Node
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.wordlayers.lesson.v1"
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
def node(x,parent=None,depth=0):
    if depth>3 or type(x) is not dict or set(x)!={"hidden","pieces"} or type(x["hidden"]) is not bool or type(x["pieces"]) is not list or not 0<=len(x["pieces"])<=5:raise ValueError("layer fields, Boolean flag, up to five pieces and depth <=3")
    n=Node("span",{"hidden":""}if x["hidden"]else {},0,parent)
    for p in x["pieces"]:
        if type(p) is str:
            if len(p)>48 or (p and not p.isprintable()):raise ValueError("printable text pieces up to 48 characters")
            n.children.append(p)
        else:n.children.append(node(p,n,depth+1))
    return n
def evaluate(raw):
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cards")
    title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    cs=o["cards"]
    if type(cs) is not list or not 1<=len(cs)<=16:raise ValueError("1-16 cards")
    rows=[];seen=set()
    for c in cs:
        fields(c,"id layers");k=c["id"]
        if not ident(k) or k in seen:raise ValueError("unique card id")
        seen.add(k);n=node(c["layers"]);a=n.text(skip_hidden=False);v=n.text()
        rows.append({"id":k,"all_text":a,"visible_text":v,"all_word_count":len(a.split()),"visible_word_count":len(v.split()),"same_text":a==v})
    return {"schema":"stackweft.wordlayers.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"cards":rows}
def bundle(raw):
    r=evaluate(raw);o=json.loads(raw);q=[r["title"],CREDIT,"","Each fictional group has an explicit hidden flag. Read ordered text pieces; compare all text with the view omitting every hidden group and its descendants. Collapse runs of whitespace into one space."]
    a=[r["title"]+" - answer key",CREDIT]
    for c,row in zip(o["cards"],r["cards"]):
        q.append(c["id"]+": "+json.dumps(c["layers"],ensure_ascii=True)+"; all text ____; visible text ____; word counts ____")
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
        print("WordLayers:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
