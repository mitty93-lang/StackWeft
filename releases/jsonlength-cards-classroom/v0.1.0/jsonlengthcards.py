"""Fictional two-string JSON serialization and byte-count arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.jsonlengthcards.lesson.v1"
MAX_PACKET=8*1024*1024
def sha(b):return hashlib.sha256(b).hexdigest()
def packet_enc(x):return (json.dumps(x,sort_keys=True,ensure_ascii=True,indent=2)+"\n").encode()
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
FRAGMENT_SHA="c258c01c1e86dff1f6598c50a3b23bc0bd6a351453a4d08064a9563b638bba65"
def enc(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
def source():
    p=Path(__file__).resolve().parent/"upstream"/"json-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native serialization mismatch")
ALLOWED=set('ABéΩ🟠 "\\\n\t')
def card(a,b):
    obj={"b":b,"a":a};native=enc(obj)
    ascii_form=json.dumps(obj,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+"\n"
    raw_chars=len(a)+len(b);raw_bytes=len(a.encode())+len(b.encode())
    return dict(a=a,b=b,raw_characters=raw_chars,raw_utf8_bytes=raw_bytes,native_literal=native,native_characters=len(native),native_utf8_bytes=len(native.encode()),ascii_literal=ascii_form,ascii_bytes=len(ascii_form.encode()),ascii_minus_native_bytes=len(ascii_form.encode())-len(native.encode()))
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
        fields(c,"id a b");k,a,b=c["id"],c["a"],c["b"]
        if not ident(k) or k in seen or any(type(s) is not str or len(s)>12 or any(ch not in ALLOWED for ch in s)for s in (a,b)):raise ValueError("unique id, two invented strings 0-12 allowed symbols")
        seen.add(k);out.append(dict(id=k,**card(a,b)))
    return {"schema":"stackweft.jsonlengthcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For fixed keys a and b, encode as sorted two-entry JSON with two-space indentation and terminal LF. Compare native UTF-8 non-ASCII-preserving form with ASCII-escaped form. Count raw string characters/bytes, complete serialized character/byte lengths and ASCII minus native bytes. JSON string depictions preserve quotes, backslashes, and line/tab markers."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": a "+json.dumps(row["a"])+"; b "+json.dumps(row["b"])+"; raw lengths ____; native literal and lengths ____; ASCII literal and length ____; byte difference ____")
        a.append(json.dumps(row,sort_keys=True,ensure_ascii=True))
    files={"lesson.json":raw,"report.json":packet_enc(r),"worksheet.txt":("\n".join(q)+"\n").encode(),"answer-key.txt":("\n".join(a)+"\n").encode()}
    files["manifest.json"]=packet_enc({"files":{k:sha(v) for k,v in sorted(files.items())}})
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
        print("JsonLengthCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
