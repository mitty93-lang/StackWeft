"""Fictional classroom agenda review and explicit reading-copy handoff."""
import argparse,hashlib,html,io,json,re,sys,zipfile
from pathlib import Path
CREDIT="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC"
def sha(b):return hashlib.sha256(b).hexdigest()
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,ensure_ascii=True,allow_nan=False)+"\n").encode()
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d
def reject(v):raise ValueError("invalid number")
def parse(b):return json.loads(b.decode("utf-8"),object_pairs_hook=unique,parse_constant=reject)
def keys(x,s):
    if type(x)is not dict or set(x)!=set(s.split()):raise ValueError("unexpected record fields")
def ident(x):
    if type(x)is not str or not re.fullmatch("[a-z][a-z0-9-]{0,39}",x):raise ValueError("invalid fictional ID")
    return x
def text(x,n):
    if type(x)is not str or not 1<=len(x)<=n or x!=x.strip() or any(not c.isprintable() for c in x):raise ValueError("invalid printable text")
    return x
def pin(x):
    if type(x)is not str or not re.fullmatch("[a-f0-9]{64}",x):raise ValueError("exact digest required")
    return x
def read(path):
    p=Path(path)
    if p.is_symlink() or not p.is_file():raise ValueError("local regular input required")
    with p.open("rb") as f:b=f.read(131073)
    if len(b)>131072:raise ValueError("source too large")
    return b
def inspect(raw):
    x=parse(raw);keys(x,"schema title items")
    if x["schema"]!="agendacue.classroom.v1":raise ValueError("wrong schema")
    text(x["title"],100)
    if type(x["items"])is not list or not 1<=len(x["items"])<=24:raise ValueError("1–24 agenda items")
    ids=set();proposal_ids=set();rows=[]
    for item in x["items"]:
        keys(item,"id question proposals");i=ident(item["id"])
        if i in ids:raise ValueError("duplicate item ID")
        ids.add(i);text(item["question"],240);p=item["proposals"]
        if type(p)is not list or len(p)>8:raise ValueError("maximum eight proposals per item")
        for a in p:
            keys(a,"id text");q=ident(a["id"]);text(a["text"],400)
            if q in proposal_ids:raise ValueError("duplicate proposal ID")
            proposal_ids.add(q)
        rows.append({"id":i,"question":item["question"],"proposals":p})
    r={"schema":"agendacue.review.v1","credit":CREDIT,"source_sha256":sha(raw),"title":x["title"],"items":rows}
    r["review_sha256"]=sha(wire(r));return r
def approved(raw,decision):
    r=inspect(raw);d=parse(decision);keys(d,"schema source_sha256 review_sha256 decisions")
    if d["schema"]!="agendacue.decisions.v1" or pin(d["source_sha256"])!=r["source_sha256"] or pin(d["review_sha256"])!=r["review_sha256"]:raise ValueError("stale review or source")
    if type(d["decisions"])is not list or len(d["decisions"])!=len(r["items"]):raise ValueError("one explicit disposition per item")
    mapped={}
    for a in d["decisions"]:
        keys(a,"item disposition proposal");key=ident(a["item"])
        if key in mapped:raise ValueError("duplicate disposition")
        if a["disposition"] not in ("accepted","open","parked"):raise ValueError("unknown disposition")
        if a["disposition"]=="accepted":ident(a["proposal"])
        elif a["proposal"] is not None:raise ValueError("unaccepted item cannot carry selected proposal")
        mapped[key]=a
    if set(mapped)!={x["id"] for x in r["items"]}:raise ValueError("disposition inventory differs")
    minutes=[];counts={v:0 for v in ("accepted","open","parked")}
    for item in r["items"]:
        a=mapped[item["id"]];stance=a["disposition"];choice=None
        if stance=="accepted":
            choice=next((t for t in item["proposals"] if t["id"]==a["proposal"]),None)
            if choice is None:raise ValueError("proposal does not belong to item")
        counts[stance]+=1
        minutes.append({"item":item["id"],"question":item["question"],"disposition":stance,"selected":choice})
    n={"schema":"agendacue.reading-copy.v1","credit":CREDIT,"title":r["title"],"source_sha256":r["source_sha256"],"review_sha256":r["review_sha256"],"decisions_sha256":sha(decision),"counts":counts,"items":minutes};n["receipt_sha256"]=sha(wire(n));return n
def export(raw,decisions):
    r=approved(raw,decisions);sections=[]
    for a in r["items"]:
        s=a["selected"];sections.append("<section><h2>"+html.escape(a["item"])+": "+html.escape(a["question"])+"</h2><p>Disposition: "+html.escape(a["disposition"])+"</p>"+("<p>Selected proposal: "+html.escape(s["text"])+"</p>" if s else "")+"</section>")
    page=("<!doctype html><html lang=en><meta charset=utf-8><title>Agenda reading copy</title><style>body{font:16px system-ui;max-width:800px;margin:2rem auto}</style><main><h1>"+html.escape(r["title"])+"</h1><p>Explicit classroom dispositions only.</p>"+"".join(sections)+"<footer>"+CREDIT+"</footer></main></html>").encode()
    files={"minutes.json":wire(r),"reader.html":page}
    files["SHA256SUMS"]="".join(f"{sha(b)}  {k}\n" for k,b in sorted(files.items())).encode()
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w") as z:
        for k,b in sorted(files.items()):
            i=zipfile.ZipInfo(k,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
    return buf.getvalue()
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest="mode",required=True)
    x=s.add_parser("review");x.add_argument("source")
    x=s.add_parser("preview");x.add_argument("source");x.add_argument("decisions")
    for m in ("export","verify"):
        x=s.add_parser(m);x.add_argument("source");x.add_argument("decisions");x.add_argument("archive");x.add_argument("--expected-receipt",required=True)
    a=p.parse_args()
    try:
        raw=read(a.source)
        if a.mode=="review":r=inspect(raw)
        else:
            d=read(a.decisions);r=approved(raw,d)
            if a.mode!="preview":
                if pin(a.expected_receipt)!=r["receipt_sha256"]:raise ValueError("stale minutes preview")
                b=export(raw,d);q=Path(a.archive)
                if a.mode=="export":
                    with q.open("xb") as f:f.write(b)
                elif q.is_symlink() or not q.is_file() or q.stat().st_size!=len(b) or q.read_bytes()!=b:raise ValueError("archive differs from exact replay")
                r={"archive_sha256":sha(b),"mode":a.mode,"receipt_sha256":r["receipt_sha256"]}
        print(wire(r).decode(),end="")
    except (ValueError,TypeError,KeyError,RecursionError,OverflowError,OSError):p.exit(2,"Agenda review rejected: invalid record, stale review or archive mismatch\n")
if __name__=="__main__":main()
