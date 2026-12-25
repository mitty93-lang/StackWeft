"""Fictional triangular number-table notation."""
import argparse,hashlib,io,json,re,sys,zipfile
from pathlib import Path

CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
SCHEMA="stackweft.pairtriangle.lesson.v1"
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
FRAGMENT_SHA="e3ef06832a2049cdfcedee4fa081beff2ec273dd76f8ebf8ff7091dea39c1c2b"
def source():
    raw=read(Path(__file__).resolve().parent/"upstream"/"pair-fragment.py.txt",150)
    if sha(raw)!=FRAGMENT_SHA or raw not in Path(__file__).read_bytes():raise ValueError("native pair expression mismatch")
def pair(m,a,b):
    return m['pairs'][max(a,b)][min(a,b)]
def card(table,a,b):
    n=len(table);m={"pairs":table};i,j=max(a,b)-1,min(a,b)-1
    matrix=[[None if r==c else pair(m,r,c) for c in range(n)] for r in range(n)]
    flat=[v for row in table for v in row]
    return dict(size=n,lower_triangle=table,first=a,second=b,stored_row=i+1,stored_column=j+1,value=pair(m,a-1,b-1),reverse_value=pair(m,b-1,a-1),symmetric_table=matrix,stored_cells=len(flat),expanded_off_diagonal_cells=2*len(flat),stored_sum=sum(flat),expanded_off_diagonal_sum=sum(v for row in matrix for v in row if v is not None))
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
        fields(c,"id lower_triangle first second");k,t,a,b=c["id"],c["lower_triangle"],c["first"],c["second"]
        if not ident(k) or k in seen or type(t)is not list or not 2<=len(t)<=5 or any(type(row)is not list or len(row)!=i or any(type(x)is not int or not -9<=x<=9 for x in row) for i,row in enumerate(t)) or any(type(x)is not int or not 1<=x<=len(t) for x in (a,b)) or a==b:raise ValueError("unique id; 2..5 triangular rows; integers -9..9; distinct one-based pair")
        seen.add(k);out.append(dict(id=k,**card(t,a,b)))
    return {"schema":"stackweft.pairtriangle.report.v1","title":title,"credit":CREDIT,"source_sha256":sha(raw),"native_fragment_sha256":FRAGMENT_SHA,"cards":out}
def bundle(raw):
    r=evaluate(raw);q=[r["title"],CREDIT,"","For each invented triangular number table, row 1 is empty and row r contains r-1 values. Find the stored row and column for the selected distinct pair; read the value and the reversed-pair value. Reconstruct the symmetric square table with an undefined diagonal. Count and sum stored entries and expanded off-diagonal entries."]
    a=[r["title"]+" - answer key",CREDIT]
    for row in r["cards"]:
        q.append(row["id"]+": triangle "+json.dumps(row["lower_triangle"])+"; pair "+str(row["first"])+", "+str(row["second"])+"; stored row/col ____; value/reverse ____; square table ____; stored count/sum ____; expanded count/sum ____")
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
        print("PairTriangleCards:",e,file=sys.stderr);return 2
if __name__=="__main__":sys.exit(main())
