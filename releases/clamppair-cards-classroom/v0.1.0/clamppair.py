"""Fictional fixed-interval integer clamp arithmetic."""
import argparse,hashlib,io,json,re,sys,zipfile
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.clamppair.lesson.v1"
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
FRAGMENT_SHA="72b2c21faaa6331497352a65089e2d117ed466adf3fec06b8d2652bac18f524c"
def source():
    raw=read(Path(__file__).resolve().parent/"upstream"/"clamp-fragment.txt",80)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native clamp expression mismatch")
def clamp(b):
    return min(100,max(0,b))
def term(n):
    v=clamp(n)
    return dict(value=n,clamped=v,region="below" if n<0 else "above" if n>100 else "inside",signed_adjustment=v-n,adjustment_magnitude=abs(v-n),second_clamp=clamp(v))
def card(a,b):
    p,q=term(a),term(b);x,y=p["clamped"],q["clamped"];gap=abs(b-a);new=abs(y-x)
    return dict(first=p,second=q,original_signed_difference=b-a,clamped_signed_difference=y-x,original_gap=gap,clamped_gap=new,gap_reduction=gap-new,same_after_clamp=x==y,originally_equal=a==b)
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
        fields(c,"id first second");k,a,b=c["id"],c["first"],c["second"]
        if not ident(k) or k in seen or any(type(x)is not int or not -20<=x<=120 for x in (a,b)):raise ValueError("unique id; two integers -20..120")
        seen.add(k);out.append(dict(id=k,**card(a,b)))
    return {"schema":"stackweft.clamppair.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented pair of integers, replace a value below zero with zero, a value above 100 with 100, otherwise keep it. Give both replacements, signed adjustment and magnitude, second application, signed differences and absolute gaps before/after, gap reduction and equality before/after."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": values "+str(row["first"]["value"])+" and "+str(row["second"]["value"])+"; clamp/regions ____; adjustments/magnitudes ____; clamp twice ____; signed differences/gaps/reduction ____; equal before/after ____")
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
        print("ClampPairCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
