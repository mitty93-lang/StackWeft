"""Fictional prefix membership and exact set difference."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.earliersetcards.lesson.v1"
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
FRAGMENT_SHA="ee5f0a84d0e4d32562804cb53fcf631f007252d97d40c55ff1df2d0a2f5c0d04"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"prefix-fragment.txt";raw=read(p,100)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native prefix difference mismatch")
def missing(g,covered):
    return sorted(set(g['requires'])-covered)
def card(row,requirements):
    covered=set();entries=[]
    for i,(symbol,required) in enumerate(zip(row,requirements)):
        lack=missing({"requires":required},covered)
        future=set(row[i+1:]);seen_now=set(required)&covered
        entries.append(dict(position=i+1,symbol=symbol,required=required,earlier=sorted(covered),present=sorted(seen_now),missing=lack,missing_later=sorted(set(lack)&future),missing_not_later=sorted(set(lack)-future)))
        covered.add(symbol)
    return dict(row=row,requirements=requirements,entries=entries,all_present_count=sum(not e["missing"]for e in entries),missing_count=sum(bool(e["missing"])for e in entries))
def evaluate(raw):
    source()
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cards");title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip()or not title.isprintable():raise ValueError("invalid lesson")
    cs=o["cards"]
    if type(cs) is not list or not 1<=len(cs)<=32:raise ValueError("1-32 cards")
    out=[];seen=set()
    for c in cs:
        fields(c,"id row requirements");k,r,v=c["id"],c["row"],c["requirements"]
        if not ident(k) or k in seen or type(r)is not list or len(r)>8 or any(type(x)is not str or x not in "ABCD" or len(x)!=1 for x in r)or type(v)is not list or len(v)!=len(r)or any(type(q)is not list or len(q)>4 or any(type(x)is not str or x not in "ABCD"or len(x)!=1 for x in q)or len(set(q))!=len(q)for q in v):raise ValueError("unique id, 0-8 invented single A-D symbols and one distinct required set per position")
        seen.add(k);out.append(dict(id=k,**card(r,v)))
    return {"schema":"stackweft.earliersetcards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For every invented symbol position, write the set of symbols strictly earlier, intersect with the corresponding required set, and subtract to find missing symbols. Of the missing symbols, mark which occur strictly later. The current position itself is neither earlier nor later. Keep the authored row unchanged."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": row "+str(row["row"])+"; required sets "+str(row["requirements"])+"; earlier/present/missing ____; missing later/not later ____; position totals ____")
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
        print("EarlierSetCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
