"""Fictional fixed glyph decomposition and ASCII codepoint counting."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.asciiformcards.lesson.v1"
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
import unicodedata
FRAGMENT_SHA="8fccd13ef8b2d2827d9a903b73e8e6dc951f6b1d6acacdf8f6ae82d2422fb3e6"
MARKS={"A","a","é","e\u0301","ﬁ","²","①","Ω","🟠"}
def source():
    p=Path(__file__).resolve().parent/"upstream"/"form-fragment.txt";raw=read(p,1000)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native form expression mismatch")
def native(s):
    return unicodedata.normalize("NFKD",s.casefold()).encode("ascii","ignore").decode()
def points(s):return [f"U+{ord(c):04X}"for c in s]
def one(s):
    folded=s.casefold();decomp=unicodedata.normalize("NFKD",folded)
    kept=[i+1 for i,c in enumerate(decomp)if ord(c)<128];dropped=[i+1 for i,c in enumerate(decomp)if ord(c)>=128];ascii_text=native(s)
    if ascii_text!="".join(decomp[i-1]for i in kept):raise ArithmeticError("native projection mismatch")
    return dict(mark=s,raw_codepoints=points(s),folded_codepoints=points(folded),decomposed_codepoints=points(decomp),kept_positions=kept,dropped_positions=dropped,ascii_text=ascii_text,ascii_length=len(ascii_text),dropped_count=len(dropped))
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
        fields(c,"id marks");k,v=c["id"],c["marks"]
        if not ident(k) or k in seen or type(v)is not list or len(v)>12 or any(type(s)is not str or s not in MARKS for s in v):raise ValueError("unique id and 0-12 marks from fixed classroom inventory")
        seen.add(k);rows=[one(s)for s in v];out.append(dict(id=k,marks=rows,total_ascii=sum(x["ascii_length"]for x in rows),total_dropped=sum(x["dropped_count"]for x in rows)))
    return {"schema":"stackweft.asciiformcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each fixed invented mark write source code points, casefolded sequence and NFKD decomposition. Keep only ASCII code points below128; record kept and dropped one-based positions in the decomposed sequence. Write ASCII result and counts. JSON escapes depict literal symbols and code points."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": marks "+json.dumps([x["mark"]for x in row["marks"]])+"; raw/folded/decomposed ____; kept/dropped positions ____; ASCII output/counts ____")
        a.append(json.dumps(row,sort_keys=True,ensure_ascii=True))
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
        print("AsciiFormCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
