"""ShelfThread: local reading-note vault and catalog-trained shelf suggestions."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import unicodedata

AUTHOR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SOURCE="https://www.gutenberg.org/cache/epub/feeds/pg_catalog.csv"
CLASSES={"B":"Philosophy and related fields","D":"World history","H":"Social sciences",
         "P":"Language and literature","Q":"Science","T":"Technology"}
RUN=Path(__file__).resolve().parent/"verified-run"
TOKEN=re.compile(r"[a-z]{2,}")
SAFE_ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")

def digest(b):return hashlib.sha256(b).hexdigest()
def enc(x):return json.dumps(x,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)+"\n"
def obj_sha(x):return digest(enc(x).encode())
def tokens(s):
    return TOKEN.findall(unicodedata.normalize("NFKD",s.casefold()).encode("ascii","ignore").decode())

def bounded(s,n):
    if not isinstance(s,str) or not 1<=len(s)<=n or not s.strip() or any(ord(c)<32 and c not in "\t\n" for c in s):
        raise ValueError("invalid title, note or tag length")
    return s.strip()

def tag(s):
    v=bounded(s,40).casefold()
    if not re.fullmatch(r"[a-z0-9]+(?:[- ][a-z0-9]+)*",v):
        raise ValueError("tags must be letters, numbers, spaces or hyphens")
    return v

def read_model(p):
    if p.stat().st_size>3_000_000:raise ValueError("model too large")
    raw=p.read_bytes();w=json.loads(raw)
    if w["schema"]!="shelfthread.weights.v1" or w["attribution"]!=AUTHOR or set(w["priors"])!=set(CLASSES) or w["method"] not in ("words","pairs"):
        raise ValueError("model identity mismatch")
    if set(w["denominators"])!=set(CLASSES) or any(type(v) is not int or v<=0 for v in w["denominators"].values()):
        raise ValueError("invalid class denominators")
    for a in w["terms"].values():
        if not isinstance(a,list) or len(a)!=len(CLASSES) or any(type(v) is not int or v<0 for v in a):
            raise ValueError("invalid feature counts")
    return w,digest(raw)

def feats(t,kind):
    a=tokens(t)
    return set(a) | ({f"{x} {y}" for x,y in zip(a,a[1:])} if kind=="pairs" else set())

def rank(w,t):
    enabled=sorted(feats(t,w["method"]) & w["terms"].keys())
    scores=[]
    for i,k in enumerate(CLASSES):
        d=w["denominators"][k]
        s=math.log(w["priors"][k])
        for x in enabled:
            s+=math.log((1+w["terms"][x][i])/d)
        scores.append((s,k))
    labels=[k for _,k in sorted(scores,key=lambda x:(-x[0],x[1]))[:3]]
    return {"title":t,"matched_terms":len(enabled),"suggestions":[{"code":k,"name":CLASSES[k]} for k in labels] if enabled else []}

def build(rows,kind,limit):
    labels=Counter(r["shelf"] for r in rows);cd=defaultdict(Counter)
    for r in rows:
        for t in feats(r["title"],kind):
            cd[t][r["shelf"]]+=1
    terms=sorted(cd,key=lambda t:(-sum(cd[t].values()),t))[:limit]
    terms=[t for t in terms if sum(cd[t].values())>=3]
    return {"schema":"shelfthread.weights.v1","method":kind,"attribution":AUTHOR,
            "priors":{k:labels[k] for k in CLASSES},
            "terms":{t:[cd[t][k] for k in CLASSES] for t in terms},
            "denominators":{k:len(terms)+sum(cd[t][k] for t in terms) for k in CLASSES}}

def dataset(p):
    if p.stat().st_size>40_000_000:raise ValueError("catalogue too large")
    raw=p.read_bytes()
    rdr=csv.DictReader(io.StringIO(raw.decode("utf-8-sig"),newline=""))
    if not {"Title","Language","Type","Authors","LoCC","Text#"}.issubset(rdr.fieldnames or []):
        raise ValueError("missing public bibliographic columns")
    rows=[]; ids=set()
    for rr in rdr:
        t=rr["Title"] or ""
        authors=[a.strip().casefold() for a in (rr["Authors"] or "").split(";") if a.strip()]
        loc={m[0] for a in (rr["LoCC"] or "").split(";") if (m:=re.match(r"[A-Z]",a.strip()))}
        if rr["Type"]!="Text" or rr["Language"]!="en" or not 1<=len(authors)<=3 or len(loc)!=1 or not loc<=CLASSES.keys():
            continue
        ts=tokens(t)
        if len(ts)<2 or len(t)>300 or any(re.search(r"\b(?:unknown|various|anonymous)\b",a) for a in authors):
            continue
        key=" ".join(ts); ident=int(rr["Text#"])
        if ident in ids:raise ValueError("duplicate public catalogue ID")
        ids.add(ident)
        rows.append({"title":" ".join(t.split()),"title_key":key,"authors":authors,"id":ident,"shelf":next(iter(loc))})
    return digest(raw),rows

def assign(rows):
    parent={}
    def find(x):
        parent.setdefault(x,x)
        while x!=parent[x]:
            parent[x]=parent[parent[x]];x=parent[x]
        return x
    for r in rows:
        a=find("t:"+r["title_key"])
        for name in r["authors"]:
            b=find("a:"+name); lo,hi=sorted((a,b));parent[hi]=lo;a=lo
    groups={0:[],1:[],2:[]}
    for r in rows:
        group=find("t:"+r["title_key"])
        code=int(digest(group.encode())[:8],16)%10
        groups[0 if code<7 else 1 if code<8 else 2].append(r)
    for a in groups.values():a.sort(key=lambda x:x["id"])
    return groups

def evidence(arr,w,majority):
    top=three=covered=0; hits=Counter()
    for r in arr:
        x=rank(w,r["title"])["suggestions"]
        if x:
            covered+=1
            if x[0]["code"]==r["shelf"]:
                top+=1;hits[r["shelf"]]+=1
            three+=r["shelf"] in [g["code"] for g in x]
    return {"rows":len(arr),"top1":top,"top3":three,"covered":covered,
            "rows_by_class":dict(Counter(r["shelf"] for r in arr)),"correct_top1_by_class":dict(hits),
            "holdout_majority_count":sum(r["shelf"]==majority for r in arr)}

def train(src,out):
    h,rows=dataset(src)
    g=assign(rows);fit,val,held=(g[i] for i in range(3))
    if any(min(Counter(r["shelf"] for r in s).get(k,0) for k in CLASSES)<10 for s in g.values()):
        raise ValueError("class support too small")
    options=((1800,"words"),(3200,"words"),(3200,"pairs"),(5500,"pairs"))
    maj=Counter(r["shelf"] for r in fit).most_common(1)[0][0]
    vals=[]
    for size,kind in options:
        s=evidence(val,build(fit,kind,size),maj)
        vals.append({"terms_limit":size,"method":kind,**s})
    def balanced(s):
        return round(sum(s["correct_top1_by_class"].get(k,0)/s["rows_by_class"][k] for k in CLASSES)/len(CLASSES),8)
    best=max(range(len(vals)),key=lambda i:(balanced(vals[i]),vals[i]["top3"],-i))
    n,kind=options[best];all_fit=fit+val
    w=build(all_fit,kind,n); w["source_sha256"]=h
    comp=build(all_fit,"words",1800)
    maj=Counter(r["shelf"] for r in all_fit).most_common(1)[0][0]
    a=evidence(held,w,maj); b=evidence(held,comp,maj)
    e={"schema":"shelfthread.evaluation.v1","source_sha256":h,"eligible_records":len(rows),
       "initial_fit":len(fit),"development":len(val),"refit":len(all_fit),"heldout_ids_sha256":obj_sha([x["id"] for x in held]),
       "heldout":a,"unigram_baseline":b,"heldout_macro_top1":balanced(a),"unigram_macro_top1":balanced(b),
       "selected":vals[best],"development_options":vals}
    selected={k:next(x for x in held if x["shelf"]==k) for k in sorted(CLASSES)}
    ex=[{"id":str(x["id"]),"title":x["title"],"shelf":x["shelf"]} for x in selected.values()]
    out.mkdir()
    for n,x in (("weights",w),("evaluation",e),("example",ex),("example-suggestions",[rank(w,r["title"]) for r in ex])):
        with (out/(n+".json")).open("x",encoding="utf-8",newline="\n") as f:
            f.write(enc(x))

def open_db(c):
    c.execute("CREATE TABLE IF NOT EXISTS entries(id TEXT PRIMARY KEY,title TEXT NOT NULL,note TEXT NOT NULL,tags TEXT NOT NULL,rev TEXT NOT NULL)")

def entry(ident,title,note,labels):
    if not SAFE_ID.fullmatch(ident):raise ValueError("invalid local ID")
    title=bounded(title,300);note=bounded(note,12000)
    tags=sorted(set(map(tag,labels)))
    if len(tags)>40:raise ValueError("too many tags")
    r={"id":ident,"title":title,"note":note,"tags":tags}; r["rev"]=obj_sha(r)
    return r

def add(db,x,expected):
    with sqlite3.connect(db,timeout=3) as c:
        c.execute("BEGIN IMMEDIATE");open_db(c)
        old=c.execute("SELECT rev FROM entries WHERE id=?",(x["id"],)).fetchone()
        if old and old[0]==x["rev"]:
            return {"state":"unchanged","entry":x}
        if (old[0] if old else None)!=expected:
            raise ValueError("note revision mismatch")
        c.execute("INSERT OR REPLACE INTO entries VALUES(?,?,?,?,?)",
                  (x["id"],x["title"],x["note"],enc(x["tags"]),x["rev"]))
    return {"state":"updated" if old else "created","entry":x}

def search(db,q,label):
    qt=set(tokens(q))
    label=tag(label) if label else None
    if not qt and not label:raise ValueError("expected query or tag")
    hits=[]
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=3) as c:
        for ident,title,note,labs,rev in c.execute("SELECT id,title,note,tags,rev FROM entries"):
            x=entry(ident,title,note,json.loads(labs))
            if x["rev"]!=rev:raise ValueError("stored record digest mismatch")
            if label and label not in x["tags"]:continue
            a,b=set(tokens(title)),set(tokens(note))
            score=3*len(qt&a)+len(qt&b)
            if not qt or score:
                hits.append((score,x))
    return {"results":[x for _,x in sorted(hits,key=lambda q:(-q[0],q[1]["id"]))[:100]]}

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    a=s.add_parser("train");a.add_argument("source",type=Path);a.add_argument("out",type=Path)
    a=s.add_parser("suggest");a.add_argument("title",nargs="?");a.add_argument("--batch",type=Path);a.add_argument("--weights",type=Path,default=RUN/"weights.json")
    a=s.add_parser("save");a.add_argument("db",type=Path);a.add_argument("id");a.add_argument("title");a.add_argument("--note-file",type=Path,required=True);a.add_argument("--tag",action="append",default=[]);a.add_argument("--expected")
    a=s.add_parser("find");a.add_argument("db",type=Path);a.add_argument("query",nargs="?",default="");a.add_argument("--tag")
    z=p.parse_args()
    try:
        if z.cmd=="train":
            train(z.source,z.out);return 0
        if z.cmd=="suggest":
            if bool(z.title)==bool(z.batch):raise ValueError("provide one title or a batch")
            w,_=read_model(z.weights)
            if z.batch:
                if z.batch.stat().st_size>2_000_000:raise ValueError("batch too large")
                rows=json.loads(z.batch.read_text(encoding="utf-8"));o=[rank(w,bounded(x["title"],300)) for x in rows]
            else:o=rank(w,bounded(z.title,300))
        elif z.cmd=="save":
            if z.note_file.stat().st_size>48000:raise ValueError("note too large")
            o=add(z.db,entry(z.id,z.title,z.note_file.read_text(encoding="utf-8"),z.tag),z.expected)
        else:
            o=search(z.db,z.query,z.tag)
        print(enc(o),end="");return 0
    except (ValueError,TypeError,AttributeError,ArithmeticError,KeyError,OSError,sqlite3.Error,csv.Error) as e:
        print(f"ShelfThread: {e}",file=sys.stderr);return 2
if __name__=="__main__":raise SystemExit(main())

