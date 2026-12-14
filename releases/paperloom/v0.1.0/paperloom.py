"""PaperLoom: assisted open-science catalogue intake and reviewed tag export."""
import argparse
from collections import Counter
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import re
import sys
import unicodedata
import zipfile

OWNER="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MEMBER="[UCI] AAAI-14 Accepted Papers - Papers.csv"
STOP=set("the a an in on by and for of to from at is are we as with be using our their this that can approach paper method based study new results work model et al these those into more also other than have which methods over how aits its only between through has".split())
TOKEN=re.compile(r"[a-z][a-z0-9]{2,}(?:-[a-z0-9]{2,})?")
ID=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,63}")
TAG=re.compile(r"\(([A-Z]{2,6})\)$")

def sha(d): return hashlib.sha256(d).hexdigest()
def dump(o): return json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n"
def file(p, limit):
    if p.stat().st_size>limit: raise ValueError(f"{p.name} exceeds byte limit")
    return p.read_bytes()
def parse(data):
    def unique(seq):
        o={}
        for k,v in seq:
            if k in o: raise ValueError(f"duplicate key {k}")
            o[k]=v
        return o
    return json.loads(data,object_pairs_hook=unique)
def lex(s):
    return [x for x in TOKEN.findall(unicodedata.normalize("NFKC",s).lower()) if x not in STOP]
def titlekey(s):
    return tuple(lex(s))
def tokens(title,abstract,flavor):
    if flavor=="title": return set(lex(title))
    tt=lex(title); ab=lex(abstract)
    xs=set(tt+ab)
    if flavor=="combined":
        xs.update(f"{a}/{b}" for t in (tt,ab) for a,b in zip(t,t[1:]))
    return xs

def read_archive(raw):
    title_groups={}; names={}; encountered=0
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        zi=z.getinfo(MEMBER)
        if zi.file_size>2_000_000: raise ValueError("source file too large")
        f=csv.DictReader(io.StringIO(z.read(zi).decode("utf-8-sig")),strict=True)
        if f.fieldnames!=["title","authors","groups","keywords","topics","abstract"]: raise ValueError("unexpected archive fields")
        for row in f:
            encountered+=1
            title,abstract=row["title"].strip(),row["abstract"].strip()
            key=titlekey(title)
            if not key or not abstract: continue
            gs=set()
            for f in row["groups"].strip().splitlines():
                m=TAG.search(f.strip())
                if m:
                    g=m[1];gs.add(g);n=f.strip()[:m.start()].strip()
                    if g in names and names[g]!=n: raise ValueError("conflicting source labels")
                    names[g]=n
            if not gs: continue
            title_groups.setdefault(key,[]).append((title,abstract,tuple(sorted(gs))))
    duplicate=sum(len(v) for v in title_groups.values() if len(v)>1)
    rows=[v[0] for k,v in sorted(title_groups.items()) if len(v)==1]
    if encountered<300 or len(rows)<250: raise ValueError("source has too few labeled papers")
    return rows,names,encountered,duplicate

def split(rows):
    out=[[],[],[]]
    for r in rows:
        h=int(sha(("paperloom:v1:"+":".join(titlekey(r[0]))).encode())[:12],16)%10
        out[0 if h<6 else (1 if h<8 else 2)].append(r)
    return out

def train_fit(rows,codes,flavor):
    obs=Counter();counts={c:Counter() for c in codes}; tot=Counter()
    for text,ab,ys in rows:
        ts=tokens(text,ab,flavor);obs.update(ts)
        for c in set(ys)&set(codes):
            tot[c]+=1;counts[c].update(ts)
    vocab=set(sorted((x for x in obs if obs[x]>=3),key=lambda x:(-obs[x],x))[:1800])
    # Learned, smoothed positive-vs-negative likelihoods from document frequencies.
    weights={}
    for c in codes:
        n=tot[c]; m=len(rows)-n
        weights[c]={x:round(math.log((counts[c][x]+.5)/(n+1))-math.log((obs[x]-counts[c][x]+.5)/(m+1)),8)
                   for x in sorted(vocab) if counts[c][x]>=2}
    return {"flavor":flavor,"weights":weights,"prior":{c:tot[c] for c in codes}}

def ranking(text,ab,w,q):
    scores={}
    for c in sorted(w["weights"]):
        d=w["weights"][c]
        if q=="popularity": sc=float(w["prior"][c])
        else:
            ts=tokens(text,ab,w["flavor"])
            sc=sum(d[x] for x in sorted(ts&d.keys()))/math.sqrt(max(1,len(ts)))
        scores[c]=round(sc,8)
    return sorted(scores.items(),key=lambda x:(-x[1],-w["prior"][x[0]],x[0]))

def eval_rows(rows,w,kind):
    k=0;top1=0;hits=0;targets=0
    for t,a,ys in rows:
        truth=set(ys)&w["weights"].keys()
        if not truth: continue
        r=ranking(t,a,w,kind); k+=1;top1+=r[0][0] in truth
        hits+=len({c for c,_ in r[:3]}&truth); targets+=len(truth)
    return {"rows":k,"top1":top1,"true_labels_in_top3":hits,"supported_true_labels":targets}

def validate(m):
    if type(m)!=dict or set(m)!={"schema","attribution","tags","fit","development_margin","minimum_score"} or m["schema"]!="paperloom.model.v1":
        raise ValueError("unexpected model schema")
    tags=m["tags"];w=m["fit"]
    if type(tags)!=dict or not 3<=len(tags)<=80 or set(w)!={"flavor","weights","prior"} or w["flavor"] not in ("title","unigrams","combined"):
        raise ValueError("invalid weights schema")
    if not (set(tags)==set(w["weights"])==set(w["prior"])):
        raise ValueError("tag/weight mismatch")
    for c,n in tags.items():
        if not re.fullmatch("[A-Z]{2,6}",c) or not isinstance(n,str) or not 1<=len(n)<=150 or not isinstance(w["prior"][c],int) or w["prior"][c]<=0:
            raise ValueError("invalid tag")
        terms=w["weights"][c]
        if len(terms)>1800 or any(not isinstance(x,str) or len(x)>110 or type(v) not in (int,float) or not math.isfinite(v) or abs(v)>20 for x,v in terms.items()):
            raise ValueError("invalid coefficients")
    for key in ("development_margin","minimum_score"):
        v=m[key]
        if type(v) not in (float,int) or not math.isfinite(v) or v<0: raise ValueError("invalid score threshold")
    return m

def records(b):
    q=parse(b)
    if type(q)!=list or not 1<=len(q)<=1000: raise ValueError("expected list of 1–1000 paper records")
    seen=set()
    for r in q:
        if type(r)!=dict or not {"id","title"}<=set(r)<= {"id","title","abstract"} or not isinstance(r["id"],str) or not ID.fullmatch(r["id"]) or r["id"] in seen or not isinstance(r["title"],str) or not 1<=len(r["title"])<=500 or not isinstance(r.get("abstract",""),str) or len(r.get("abstract",""))>16000:
            raise ValueError("duplicate/invalid ID, title or abstract")
        seen.add(r["id"])
    return q

def review(b,wb):
    m=validate(parse(wb));out=[]
    for row in records(b):
        r=ranking(row["title"],row.get("abstract",""),m["fit"],"fitted")
        s="shortlist" if r[0][1]>m["minimum_score"] and r[0][1]-r[1][1]>=m["development_margin"] else "needs_manual_tagging"
        out.append({"id":row["id"],"status":s,"shortlist":[{"tag":x,"label":m["tags"][x],"score":y} for x,y in r[:3] if y>0] if s=="shortlist" else []})
    return {"schema":"paperloom.review.v1","input_sha256":sha(b),"weights_sha256":sha(wb),"records":out,"attribution":OWNER}

def approved(b,wb,review_bytes,choice_bytes):
    r=review(b,wb)
    if parse(review_bytes)!=r: raise ValueError("receipt does not match exact input/weights replay")
    choice=parse(choice_bytes)
    if type(choice)!=dict or set(choice)!={"review_sha256","choices"} or choice["review_sha256"]!=sha(review_bytes) or not isinstance(choice["choices"],dict):
        raise ValueError("approval must identify exact review receipt")
    choices=choice["choices"];rr=records(b);ids={x["id"] for x in rr}
    if set(choices)!=ids: raise ValueError("explicit review required for each input ID")
    tags=validate(parse(wb))["tags"];out=[]
    for row in rr:
        c=choices[row["id"]]
        if type(c)!=list or len(c)>6 or any(not isinstance(x,str) or x not in tags for x in c) or len(c)!=len(set(c)):
            raise ValueError("choose up to six distinct known tags, or [] to leave untagged")
        out.append({"id":row["id"],"tags":sorted(c)})
    return {"schema":"paperloom.approved.v1","input_sha256":r["input_sha256"],"review_sha256":sha(review_bytes),"weights_sha256":sha(wb),"records":out,"attribution":OWNER}

def fit_command(raw,out):
    rows,tags,total,dups=read_archive(raw)
    fit,dev,test=split(rows)
    found=Counter(c for _,_,cs in fit for c in cs)
    cats=sorted(c for c in found if found[c]>=10)
    eligible=lambda a:[(t,s,tuple(c for c in y if c in cats)) for t,s,y in a if set(y)&set(cats)]
    d=eligible(dev);h=eligible(test)
    if min(len(fit),len(d),len(h))<50 or len(cats)<3: raise ValueError("insufficient independently usable groups")
    models={k:train_fit(fit,cats,k) for k in ("title","unigrams","combined")}
    scores={k:eval_rows(d,m,"fitted") for k,m in models.items()}
    kind=max(scores,key=lambda k:(scores[k]["true_labels_in_top3"],scores[k]["top1"],-len(k),k))
    w=models[kind]
    gates=[]
    for margin in (0,.05,.10,.20,.35,.50):
        kept=[]
        for t,a,y in d:
            rs=ranking(t,a,w,"fitted")
            if rs[0][1]>.01 and rs[0][1]-rs[1][1]>=margin: kept.append(rs[0][0] in y)
        if kept and sum(kept)*5>=len(kept)*3: gates.append((len(kept),sum(kept),margin))
    threshold=max(gates)[2] if gates else 1.0
    m=validate({"schema":"paperloom.model.v1","attribution":OWNER,"tags":{c:tags[c] for c in cats},"fit":w,
       "development_margin":threshold,"minimum_score":.01})
    wb=dump(m).encode()
    heldout={k:eval_rows(h,model,"fitted") for k,model in models.items()}
    heldout["popularity"]=eval_rows(h,w,"popularity")
    keep=[]
    for t,a,y in h:
        r=ranking(t,a,w,"fitted")
        if r[0][1]>.01 and r[0][1]-r[1][1]>=threshold: keep.append(r[0][0] in y)
    ev={"attribution":OWNER,"source_sha256":sha(raw),"original_csv_rows":total,"duplicate_title_rows_removed":dups,
        "cohorts":{"fit":len(fit),"development_raw":len(dev),"development_eligible":len(d),"test_raw":len(test),"test_eligible":len(h)},
        "heldout_sha256":sha(dump([[sha(" ".join(titlekey(t)).encode()),y] for t,_,y in h]).encode()),
        "development":scores,"test":heldout,"selected":kind,"supported_tags":len(cats),
        "test_gate":{"surfaced":len(keep),"top1":sum(keep),"manual":len(h)-len(keep)}}
    # Use only the real published titles and group identifiers; don't distribute the source abstracts or author names.
    datum=[{"id":f"sample-{i+1}","title":t} for i,(t,a,y) in enumerate(h[:3])]
    ib=dump(datum).encode();rb=dump(review(ib,wb)).encode()
    cb=dump({"review_sha256":sha(rb),"choices":{datum[i]["id"]:list(y) for i,(_,_,y) in enumerate(h[:3])}}).encode()
    ab=dump(approved(ib,wb,rb,cb)).encode()
    out.mkdir(parents=True,exist_ok=True)
    for f,v in (("weights.json",wb),("evaluation.json",dump(ev).encode()),("example.json",ib),
                ("example-result.json",rb),("example-choices.json",cb),("example-tags.json",ab)):
        (out/f).write_bytes(v)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="cmd",required=True)
    for k in ("review","export"):
        q=s.add_parser(k);q.add_argument("input",type=Path)
        q.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
        if k=="export": q.add_argument("review",type=Path);q.add_argument("choices",type=Path)
    q=s.add_parser("train");q.add_argument("archive",type=Path);q.add_argument("output",type=Path)
    a=p.parse_args()
    try:
        if a.cmd=="train": fit_command(file(a.archive,3_000_000),a.output);return 0
        b=file(a.input,2_000_000);w=file(a.weights,2_000_000)
        r=review(b,w) if a.cmd=="review" else approved(b,w,file(a.review,3_000_000),file(a.choices,300_000))
        print(dump(r),end="");return 0
    except (ValueError,TypeError,OSError,csv.Error,KeyError,zipfile.BadZipFile) as e:
        print(f"paperloom: {e}",file=sys.stderr);return 2

if __name__=="__main__": raise SystemExit(main())
