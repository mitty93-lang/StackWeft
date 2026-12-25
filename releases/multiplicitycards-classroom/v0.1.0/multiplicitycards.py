"""Fictional classroom symbolic card multiplicities and frequency group arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from fractions import Fraction as F
from pathlib import Path
from collections import Counter
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.multiplicitycards.lesson.v1"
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
FRAGMENT_SHA="e94cd961f1ee40c457733ca28ceb87beca9538c3a5a0e286fcf71f2c0bd38e22"
def source():
    p=Path(__file__).resolve().parent/"upstream"/"multiplicity-fragment.txt";raw=read(p,1024)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("exact native fragment mismatch")
def native_counts(vals):
   groups=Counter(vals);fails=sum(n for value,n in groups.items() if n>1)
   return groups,fails
def evaluate(raw):
    source()
    if len(raw)>65536:raise ValueError("lesson too large")
    o=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError("nonfinite")))
    fields(o,"schema title cases")
    title=o["title"]
    if o["schema"]!=SCHEMA or type(title) is not str or not 1<=len(title)<=120 or title!=title.strip() or not title.isprintable():raise ValueError("invalid lesson")
    cs=o["cases"]
    if type(cs) is not list or not 1<=len(cs)<=32:raise ValueError("1-32 cases required")
    seen=set();out=[]
    for c in cs:
        fields(c,"id cards");k,vs=c["id"],c["cards"]
        if not ident(k) or k in seen or type(vs) is not list or not 0<=len(vs)<=12 or any(type(v) is not str or v not in ("A","B","C","D") for v in vs):raise ValueError("unique id and 0-12 symbolic A-D cards required")
        seen.add(k);counts,participating=native_counts(vs)
        occupied=len(counts);single=sum(n==1 for n in counts.values());repeated=sum(n>1 for n in counts.values());extras=len(vs)-occupied
        if participating!=len(vs)-single or extras!=participating-repeated:raise ArithmeticError("multiplicity identities disagree")
        out.append({"id":k,"card_count":len(vs),"counts":{a:counts[a]for a in "ABCD"},"occupied_kinds":occupied,"singleton_cards":single,"repeated_kinds":repeated,"repeated_membership_cards":participating,"extra_copies_beyond_first":extras})
    return {"schema":"stackweft.multiplicitycards.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cases":out}
def bundle(raw):
    r=evaluate(raw);o=json.loads(raw);q=[r["title"],CREDIT,"","For each invented card row, tally A,B,C,D counts; distinguish occupied kinds, single-occurrence cards, repeated kinds, all cards in repeated kinds, and copies beyond the first."]
    a=[r["title"]+" - answer key",CREDIT]
    for c,row in zip(o["cases"],r["cases"]):
        q.append(c["id"]+": "+str(c["cards"])+"; counts ____; occupied ____; singles ____; repeated kinds ____; repeated membership ____; extra copies ____")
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
        print("MultiplicityCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
