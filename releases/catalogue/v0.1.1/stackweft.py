"""Validate and query a StackWeft catalogue JSON file without network access."""
import argparse,csv,json,sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit
TYPES={"product","service","tool","resource"}

def distinct(items,label):
    keys=set()
    for row in items:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"].strip() or row["id"] in keys:
            raise ValueError("invalid or duplicate "+label+" ID")
        keys.add(row["id"])
    return keys

def validate(d):
    if not isinstance(d,dict) or d.get("schema")!="stackweft.market-catalogue.v1":
        raise ValueError("unsupported schema")
    cats=d.get("categories"); offerings=d.get("offerings"); sources=d.get("sources")
    if not isinstance(cats,list) or not cats or not isinstance(offerings,list) or not isinstance(sources,dict):
        raise ValueError("expected categories, offerings and sources")
    keys=distinct(cats,"category");distinct(offerings,"offering")
    for row in cats:
        if row.get("type") not in TYPES or not all(isinstance(row.get(k),str) and row[k].strip() for k in ("domain","name")):
            raise ValueError("invalid category metadata")
        refs=row.get("domain_references")
        if not isinstance(refs,list) or not refs or any(k not in sources for k in refs):
            raise ValueError("unknown domain reference: "+row["id"])
    for row in offerings:
        refs=row.get("category_ids")
        url=row.get("source_url")
        if not isinstance(refs,list) or not refs or any(k not in keys for k in refs):
            raise ValueError("unknown category in offering")
        parsed=urlsplit(url if isinstance(url,str) else "")
        if parsed.scheme!="https" or not parsed.hostname or parsed.username:
            raise ValueError("offering requires a public HTTPS source")
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in ("name","provider","observed_on")):
            raise ValueError("incomplete offering provenance")
    return d

def select(d,text="",domain="",kind=None):
    terms=text.casefold().split()
    return [r for r in d["categories"] if (not kind or r["type"]==kind) and
            domain.casefold() in r["domain"].casefold() and
            all(t in (r["id"]+" "+r["name"]+" "+r["domain"]).casefold() for t in terms)]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.1.json"))
    p.add_argument("--search",default="");p.add_argument("--domain",default="");p.add_argument("--type",choices=sorted(TYPES))
    p.add_argument("--offerings",action="store_true",help="query named offering records rather than categories")
    p.add_argument("--format",choices=("json","csv","summary"),default="summary")
    args=p.parse_args()
    try:
        d=validate(json.loads(args.catalogue.read_text(encoding="utf-8")))
        rows=select(d,"" if args.offerings else args.search,args.domain,args.type)
        if args.offerings:
            ids={r["id"] for r in rows};terms=args.search.casefold().split()
            rows=[o for o in d["offerings"] if ids.intersection(o["category_ids"]) and all(t in (o["name"]+" "+o["provider"]).casefold() for t in terms)]
    except (OSError,ValueError,TypeError) as e:
        print(f"catalogue error: {e}",file=sys.stderr);return 2
    if args.format=="csv":
        w=csv.DictWriter(sys.stdout,fieldnames=("id","name","provider","observed_on","source_url") if args.offerings else ("id","domain","type","name"),extrasaction="ignore",lineterminator="\n")
        w.writeheader();w.writerows(rows)
    elif args.format=="json":print(json.dumps(rows,indent=2,ensure_ascii=False))
    elif args.offerings:print(json.dumps({"matching_offerings":len(rows)},indent=2))
    else:print(json.dumps({"matching_categories":len(rows),"matching_domains":len({r["domain"] for r in rows}),
                           "category_types":dict(Counter(r["type"] for r in rows)),"named_offerings":len(d["offerings"])},indent=2))
    return 0

if __name__=="__main__":sys.exit(main())
