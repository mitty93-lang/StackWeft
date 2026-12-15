"""Find neutral citation references in a local document without interpreting legal effect."""
import argparse
from collections import Counter
from hashlib import sha256
import html
import json
import math
from pathlib import Path
import re
import sys

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
SOURCE_COMMIT="92f4501906f6471838c762474e2860553f66402f"
SOURCE_DIGEST="76f902b6d69d8157ce6f293924693d73491098737f89ee8882f9d31205264809"
NEUTRAL=re.compile(r"\[((?:19|20)\d{2})\]\s*(FCAFC|FCA|HCA|AATA)\s+([1-9]\d{0,5})(?!\d)",re.I)
CUES=("attribution","credit","credited","identify","identification","author","name","link","notice",
      "metadata","copyright","photograph","image","licence","license","breach","condition","fair use",
      "sharealike","noncommercial","derivative","permission","violation","website","description","acknowledge")
FEAT={x:re.compile(r"\b"+x+r"\b",re.I) for x in CUES}

def dump(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+"\n"

def vocab(text):
    text=" ".join(text.split())
    return [x for x in CUES if FEAT[x].search(text)]

def score(m,t):
    return round(m["intercept"]+math.fsum(m["weights"][f] for f in vocab(t)),8)

def verify(m):
    if not isinstance(m,dict) or set(m)!={"schema","weights","intercept","threshold","attribution"} or m["schema"]!="stackweft.citeddesk.v1" or m["attribution"]!=CREDIT or not isinstance(m["weights"],dict) or set(m["weights"])!=set(CUES):
        raise ValueError("invalid model schema or weights")
    if any(type(v) not in (float,int) or not math.isfinite(v) or abs(v)>100 for v in (m["intercept"],m["threshold"],*m["weights"].values())):
        raise ValueError("invalid fitted coefficient")
    return m

def plain(s):
    return " ".join(html.unescape(re.sub(r"<[^>]{1,400}>"," ",s)).split())

def projection(source):
    # Static metadata owned and openly licensed by Creative Commons. Do not crawl linked opinions.
    pages=[]
    for f in sorted((source/"docs/en/cases").glob("*/index.html"),key=lambda p:int(p.parent.name)):
        case_id=f.parent.name
        text=f.read_text(encoding="utf-8")
        pages.append([case_id,sha256(text.encode()).hexdigest()])
        def pick(pattern):
            m=re.search(pattern,text,re.S)
            return plain(m[1]) if m else ""
        title=pick(r'<h2 class="hero-title b-header">(.*?)</h2>')
        country=pick(r'Country</h4>\s*<p>(.*?)</p>')
        year=pick(r'Year of resolution</h4>\s*<p>(.*?)</p>')
        summary=pick(r'Case summary</h3>\s*(.*?)<hr\s*/?>')
        tags=sorted({plain(x) for x in re.findall(r'<span class="tag case [^"]+">(.*?)</span>',text,re.S)})
        yield pages, {"id":case_id,"title":title,"country":country,"year":int(year) if year.isdigit() else None,
                       "tags":tags,"url":f"https://legaldb.creativecommons.org/en/cases/{case_id}/"}, summary

def metrics(y,guess):
    c=Counter(zip(y,guess))
    tp,fp,fn,tn=[c[k] for k in [(1,True),(0,True),(1,False),(0,False)]]
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"f1":round(2*tp/max(1,2*tp+fp+fn),8),"precision":round(tp/max(1,tp+fp),8),"recall":round(tp/max(1,tp+fn),8)}

def fit(source,out):
    entries=[]
    ds={"fit":[],"test":[]}
    final_pages=[]
    for pages,entry,summary in projection(source):
        final_pages=pages
        if not entry["title"]: continue
        entries.append(entry)
        if entry["year"] is None or not summary or not entry["tags"]:continue
        cut="fit" if entry["year"]<=2019 else "test"
        ds[cut].append((entry["id"],int("Attribution" in entry["tags"]),vocab(summary)))
    page_digest=sha256(dump(final_pages).encode()).hexdigest()
    if page_digest!=SOURCE_DIGEST: raise ValueError("Creative Commons source page manifest mismatch")
    cy=Counter(y for _,y,_ in ds["fit"])
    if len(cy)!=2 or min(cy.values())<4 or not ds["test"]: raise ValueError("insufficient case/tag data")
    freq=Counter((y,k) for _,y,f in ds["fit"] for k in f)
    p={y:{f:(freq[y,f]+1)/(cy[y]+2) for f in CUES} for y in (0,1)}
    b=math.log((cy[1]+1)/(cy[0]+1))+math.fsum(math.log((1-p[1][f])/(1-p[0][f])) for f in CUES)
    m={"schema":"stackweft.citeddesk.v1","attribution":CREDIT,"intercept":round(b,12),
       "weights":{f:round(math.log(p[1][f]/p[0][f])-math.log((1-p[1][f])/(1-p[0][f])),12) for f in CUES},"threshold":0}
    e={}
    for cut, group in ds.items():
        y=[y for _,y,_ in group]
        e[cut]={"rows":len(group),"positive":sum(y),
                "split_sha256":sha256(dump([[a,y] for a,y,_ in group]).encode()).hexdigest(),
                "fitted":metrics(y,(round(m["intercept"]+math.fsum(m["weights"][k] for k in f),8)>=0 for _,_,f in group)),
                "literal_attribution":metrics(y,("attribution" in f for _,_,f in group)),
                "fit_majority":metrics(y,(cy[1]>=cy[0] for _ in group))}
    out.mkdir(parents=True,exist_ok=True)
    for k,v in {"weights":m,"evaluation":e,"case-index":entries,"source-pages":final_pages}.items():
        (out/(k+".json")).write_text(dump(v),encoding="utf-8")

def browse(rows,query,country,tag):
    terms=query.casefold().split()
    matched=[]
    for r in rows:
        hay=" | ".join([r["title"],r["country"],str(r["year"] or ""),*r["tags"]]).casefold()
        if all(x in hay for x in terms) and (not country or r["country"].casefold()==country.casefold()) and (not tag or tag.casefold() in {x.casefold() for x in r["tags"]}):
            matched.append(r)
    return {"count":len(matched),"cases":matched}

def index_document(text,window=1,only=None):
    if not isinstance(text,str) or len(text)>8_000_000 or "\x00" in text:
        raise ValueError("expected a bounded UTF-8 plain-text judgement")
    if not isinstance(window,int) or not 0<=window<=8: raise ValueError("window is 0–8 lines")
    if only:
        key=NEUTRAL.fullmatch(only.strip())
        if not key: raise ValueError("invalid citation ID filter")
        only=" ".join([key[1],key[2].upper(),key[3]])
    lines=text.splitlines()
    grouped={}
    count=0
    for i,line in enumerate(lines):
        for hit in NEUTRAL.finditer(line):
            key=" ".join([hit[1],hit[2].upper(),hit[3]])
            if only and only!=key:continue
            a,b=max(0,i-window),min(len(lines),i+window+1)
            ctx="\n".join(lines[a:b]); row={"line":i+1,"column":hit.start()+1,"matched":hit[0],"context_first_line":a+1,"context":ctx}
            grouped.setdefault(key,[]).append(row)
            count+=1
            if count>2000: raise ValueError("too many citations; split local document")
    return {"document_sha256":sha256(text.encode()).hexdigest(),"distinct_citations":len(grouped),
            "occurrence_count":sum(map(len,grouped.values())),
            "citations":[{"key":"["+k[:4]+"]"+k[4:],"occurrences":v} for k,v in sorted(grouped.items())]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="cmd",required=True)
    t=sub.add_parser("fit");t.add_argument("archive",type=Path);t.add_argument("out",type=Path)
    s=sub.add_parser("index");s.add_argument("document",type=Path);s.add_argument("--window",type=int,default=1);s.add_argument("--citation")
    v=sub.add_parser("replay-model");v.add_argument("summary",type=Path);v.add_argument("--weights",type=Path,default=Path(__file__).with_name("verified-run")/"weights.json")
    q=sub.add_parser("browse");q.add_argument("query",nargs="?",default="");q.add_argument("--country");q.add_argument("--tag")
    a=p.parse_args()
    try:
        if a.cmd=="fit":fit(a.archive,a.out)
        elif a.cmd=="browse":
            payload=json.loads((Path(__file__).with_name("verified-run")/"case-index.json").read_text(encoding="utf-8"))
            sys.stdout.write(dump(browse(payload,a.query,a.country,a.tag)))
        elif a.cmd=="replay-model":
            if a.summary.stat().st_size>1_000_000: raise ValueError("summary exceeds size limit")
            m=verify(json.loads(a.weights.read_text(encoding="utf-8")))
            margin=score(m,a.summary.read_text(encoding="utf-8"))
            sys.stdout.write(dump({"archive_benchmark_only":True,"margin":margin,"predicted_attribution_tag":margin>=m["threshold"]}))
        else:
            if a.document.stat().st_size>8_000_000:raise ValueError("document exceeds 8 MB")
            with a.document.open(encoding="utf-8",newline="") as f:doc=f.read()
            if doc.startswith("\ufeff"):doc=doc[1:]
            sys.stdout.write(dump(index_document(doc,a.window,a.citation)))
    except (ValueError,OSError,TypeError,KeyError) as e:
        print(f"citeddesk: {e}",file=sys.stderr);return 2
    return 0

if __name__=="__main__":raise SystemExit(main())
