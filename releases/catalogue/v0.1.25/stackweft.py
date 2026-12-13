"""Validate and query a StackWeft catalogue JSON file without network access."""
import argparse,csv,json,re,sys
from collections import Counter, defaultdict
from datetime import date
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
TYPES={"product","service","tool","resource"}
LIMIT=16*1024*1024
AVAILABILITY={"existing_customers_only","generally_available","limited_access","retired"}
ISO_DATE=re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def iso_date(value):
    if not isinstance(value,str) or not ISO_DATE.fullmatch(value):
        raise ValueError("expected an ISO calendar date")
    return date.fromisoformat(value)



def unique(fields):
    result={}
    for key,value in fields:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key]=value
    return result


def valid_url(value):
    if not isinstance(value,str) or any(c.isspace() or ord(c)<33 or ord(c)==127 for c in value) or chr(92) in value:
        return False
    try:
        parts=urlsplit(value)
        if parts.scheme!="https" or parts.username is not None or parts.password is not None:
            return False
        source_hostname(parts.hostname)
        return parts.port in (None,443)
    except ValueError:
        return False


HOST_LABEL=re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?")


def source_hostname(value):
    if not isinstance(value,str) or len(value)>253 or "." not in value or any(
        not HOST_LABEL.fullmatch(label) for label in value.split(".")
    ):
        raise ValueError("source host must be a DNS hostname, without a URL, port or wildcard")
    return value.lower()


def citation_hosts(row, matching_ids=None):
    citations=row.get("capability_sources")
    if matching_ids is None:
        urls=set(citations.values()) if citations else set()
        urls.add(row["source_url"])
    elif citations is None:
        urls={row["source_url"]}
    else:
        urls={citations[k] for k in matching_ids}
    return {urlsplit(url).hostname for url in urls}


@lru_cache(maxsize=512)
def evidence_host(url):
    return urlsplit(url).hostname


def evidence_rows(offerings, category_ids, host=None):
    """Pair matching categories with their own citations."""
    for item in offerings:
        citations = item.get("capability_sources")
        for key in item["category_ids"]:
            if key not in category_ids:
                continue
            url = citations[key] if citations else item["source_url"]
            if host is not None and evidence_host(url) != host:
                continue
            yield {"offering_id":item["id"],"offering":item["name"],
                   "provider":item["provider"],"category_id":key,
                   "source_url":url,"source_scope":"category" if citations else "offering",
                   "observed_on":item["observed_on"]}


def read_catalogue(path):
    if not path.is_file():
        raise ValueError("catalogue must be a regular file")
    with path.open("rb") as stream:
        raw=stream.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("catalogue exceeds 16 MiB")
    return validate(json.loads(raw.decode("utf-8"),object_pairs_hook=unique))

def distinct(items,label):
    keys=set()
    for row in items:
        if not isinstance(row,dict) or not isinstance(row.get("id"),str) or not row["id"].strip() or row["id"] in keys:
            raise ValueError("invalid or duplicate "+label+" ID")
        keys.add(row["id"])
    return keys

def validate_availability(row):
    if "availability" not in row:
        return
    avail=row["availability"]
    if (not isinstance(avail,dict) or avail.keys()!={"state","source_url","effective_on"}
            or not isinstance(avail["state"],str) or avail["state"] not in AVAILABILITY
            or not valid_url(avail["source_url"])):
        raise ValueError("invalid availability or missing availability source")
    if iso_date(avail["effective_on"])>iso_date(row["observed_on"]):
        raise ValueError("availability effective date is after observation")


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
        if not isinstance(refs,list) or not refs or any(not isinstance(k,str) or k not in keys for k in refs) or len(set(refs))!=len(refs):
            raise ValueError("unknown category in offering")
        if not valid_url(url):
            raise ValueError("offering requires a public HTTPS source")
        if not all(isinstance(row.get(k),str) and row[k].strip() for k in ("name","provider","observed_on")):
            raise ValueError("incomplete offering provenance")
        iso_date(row["observed_on"])
        validate_availability(row)
        if "capability_sources" in row:
            citations=row["capability_sources"]
            if not isinstance(citations,dict) or citations.keys()!=set(refs) or not all(valid_url(link) for link in citations.values()):
                raise ValueError("capability citations must match the offering categories")
    return d

def select(d,text="",domain="",kind=None,category=None):
    terms=text.casefold().split()
    candidates=d["categories"]
    if category is not None:
        chosen=next((c for c in candidates if c["id"]==category),None)
        if chosen is None:
            raise ValueError("unknown category ID: "+category)
        candidates=[chosen]
    return [r for r in candidates if (not kind or r["type"]==kind) and
            domain.casefold() in r["domain"].casefold() and
            all(t in (r["id"]+" "+r["name"]+" "+r["domain"]).casefold() for t in terms)]

def coverage(categories, offerings, only_missing=False):
    counts = Counter()
    for item in offerings:
        counts.update(item["category_ids"])
    rows = [{"id":r["id"],"domain":r["domain"],"name":r["name"],
             "type":r["type"],"named_offerings":counts[r["id"]]} for r in categories]
    covered = sum(r["named_offerings"]>0 for r in rows)
    return {"categories":len(rows),"with_named_offerings":covered,
            "without_named_offerings":len(rows)-covered,
            "rows":[r for r in rows if not only_missing or not r["named_offerings"]]}


def provider_matrix(categories, offerings):
    domain_for={row["id"]:row for row in categories}
    groups=defaultdict(dict)
    for offering in offerings:
        name=offering["provider"]
        for category in offering["category_ids"]:
            if category in domain_for:
                groups[name].setdefault(category,[]).append(offering["id"])
    result=[]
    for name,by_category in sorted(groups.items(),key=lambda entry:(entry[0].casefold(),entry[0])):
        by_id=[{"id":cat,"name":domain_for[cat]["name"],"offering_ids":sorted(ids)}
               for cat,ids in sorted(by_category.items())]
        result.append({"provider":name,"categories":by_id,
                       "distinct_offerings":len({i for ids in by_category.values() for i in ids})})
    return {"provider_count":len(result),"categories_selected":len(categories),"providers":result}


def snapshot_versions(before, after):
    versions = before.get("version"), after.get("version")
    if any(not isinstance(v, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+){2}", v) for v in versions):
        raise ValueError("snapshot comparison requires numeric major.minor.patch versions")
    return versions


def snapshot_diff(before, after):
    """Compare validated snapshots by stable ID, without fetching citations."""
    v1, v2 = snapshot_versions(before, after)
    result = {"before": v1, "after": v2}
    for kind in ("categories", "offerings"):
        old = {row["id"]: row for row in before[kind]}
        new = {row["id"]: row for row in after[kind]}
        changed = []
        for key in sorted(old.keys() & new.keys()):
            if old[key] == new[key]:
                continue
            fields = []
            for field in sorted(old[key].keys() | new[key].keys()):
                a, b = old[key].get(field), new[key].get(field)
                if (field in {"category_ids", "domain_references"} and isinstance(a, list) and isinstance(b, list)
                        and all(isinstance(x, str) for x in a + b)):
                    a, b = sorted(a), sorted(b)
                if a != b or (field in old[key]) != (field in new[key]):
                    fields.append(field)
            if fields:
                changed.append({"id": key, "fields": fields})
        result[kind] = {"added": sorted(new.keys()-old.keys()), "removed": sorted(old.keys()-new.keys()),
                        "changed": changed}
    old_sources, new_sources = before["sources"], after["sources"]
    result["sources"] = {"added": sorted(new_sources.keys()-old_sources.keys()),
                         "removed": sorted(old_sources.keys()-new_sources.keys()),
                         "changed": sorted(key for key in old_sources.keys() & new_sources.keys()
                                           if old_sources[key] != new_sources[key])}
    common = {row["id"] for row in before["categories"]} & {row["id"] for row in after["categories"]}
    old_covered = {key for o in before["offerings"] for key in o["category_ids"]}
    new_covered = {key for o in after["offerings"] for key in o["category_ids"]}
    result["coverage"] = {"first_named": sorted(common & (new_covered-old_covered)),
                          "last_named_removed": sorted(common & (old_covered-new_covered)),
                          "new_categories_with_offerings": sorted(new_covered-common)}
    return result


def domain_coverage(categories, offerings):
    """Summarize categories and distinct offering IDs per selected domain."""
    by_cat = {row["id"]: row for row in categories}
    bucket = {}
    for row in categories:
        d = bucket.setdefault(row["domain"], {"category_ids":set(), "covered":set(), "offerings":set(), "types":set()})
        d["category_ids"].add(row["id"])
    for offering in offerings:
        for key in offering["category_ids"]:
            if key in by_cat:
                cat = by_cat[key]
                d = bucket[cat["domain"]]
                d["covered"].add(key)
                d["offerings"].add(offering["id"])
                d["types"].add(cat["type"])
    return [{"domain":name, "categories":len(d["category_ids"]), "covered":len(d["covered"]),
             "missing_category_ids":sorted(d["category_ids"]-d["covered"]),
             "distinct_offerings":len(d["offerings"]), "covered_types":sorted(d["types"])}
            for name,d in sorted(bucket.items())]


def citation_index(categories, offerings):
    """Group cited offering/category evidence by exact source hostname."""
    groups = defaultdict(lambda: {"offering_ids": set(), "category_ids": set(), "urls": set(), "relations": 0})
    for row in evidence_rows(offerings, {cat["id"] for cat in categories}):
        value=groups[evidence_host(row["source_url"])]
        value["offering_ids"].add(row["offering_id"])
        value["category_ids"].add(row["category_id"])
        value["urls"].add(row["source_url"])
        value["relations"]+=1
    return [{"hostname":host,**{k: sorted(v) if isinstance(v,set) else v for k,v in item.items()}}
            for host,item in sorted(groups.items())]


def overlap(data, left, right):
    """Compare cited offerings between two exact category IDs."""
    names={x["id"]:x["name"] for x in data["categories"]}
    if left==right or left not in names or right not in names:
        raise ValueError("--overlap requires two different known category IDs")
    a,b={},{}
    for row in data["offerings"]:
        for category, group in ((left,a),(right,b)):
            if category in row["category_ids"]:
                group[row["id"]]=row.get("capability_sources",{}).get(category,row["source_url"])
    return {"left":{"id":left,"name":names[left]},"right":{"id":right,"name":names[right]},
            "shared":[{"id":x,"left_source":a[x],"right_source":b[x]} for x in sorted(a.keys()&b.keys())],
            "left_only":[{"id":x,"source":a[x]} for x in sorted(a.keys()-b.keys())],
            "right_only":[{"id":x,"source":b[x]} for x in sorted(b.keys()-a.keys())]}


def type_grid(categories, offerings):
    """Summarize category coverage and distinct sources by domain and record type."""
    lookup={r["id"]:(r["domain"],r["type"]) for r in categories}
    buckets={}
    for k,pair in lookup.items():
        buckets.setdefault(pair,{"categories":set(), "mapped":set(), "offerings":set()})["categories"].add(k)
    for o in offerings:
        for k in o["category_ids"]:
            if k in lookup:
                b=buckets[lookup[k]]
                b["mapped"].add(k)
                b["offerings"].add(o["id"])
    return [{"domain":d,"type":t,"categories":len(b["categories"]),"mapped":len(b["mapped"]),
             "unmapped_ids":sorted(b["categories"]-b["mapped"]),"offering_count":len(b["offerings"])}
            for (d,t),b in sorted(buckets.items())]


def domain_delta(before, after):
    """Show each domain's offering membership changes and first listings."""
    def grouped(data):
        cats={r["id"]:r["domain"] for r in data["categories"]}
        domains={d:{"offering_ids":set(),"covered":set()} for d in cats.values()}
        for o in data["offerings"]:
            for k in o["category_ids"]:
                d=domains[cats[k]]
                d["offering_ids"].add(o["id"])
                d["covered"].add(k)
        return domains
    v1,v2=snapshot_versions(before,after)
    old,new=grouped(before),grouped(after)
    empty={"offering_ids":set(),"covered":set()}
    rows=[]
    for domain in sorted(old.keys()|new.keys()):
        a,b=old.get(domain,empty),new.get(domain,empty)
        rows.append({"domain":domain,"gained_offering_ids":sorted(b["offering_ids"]-a["offering_ids"]),
                     "lost_offering_ids":sorted(a["offering_ids"]-b["offering_ids"]),
                     "first_listing_ids":sorted(b["covered"]-a["covered"]),
                     "last_listing_removed_ids":sorted(a["covered"]-b["covered"])})
    return {"before":v1,"after":v2,"domains":rows}


def evidence_review(data, on, days, domain="", kind=None, category=None):
    """Queue cited relations older than the requested review interval."""
    cats = {c["id"]: c for c in select(data, "", domain, kind, category)}
    report = []
    for item in data["offerings"]:
        observed = iso_date(item["observed_on"])
        age = (on - observed).days
        if age < days:
            continue
        for k in item["category_ids"]:
            if k in cats:
                report.append({"offering_id":item["id"],"name":item["name"],
                               "category_id":k,"domain":cats[k]["domain"],
                               "observed_on":item["observed_on"],"age_days":age,
                               "source_url":item.get("capability_sources",{}).get(k,item["source_url"])})
    return sorted(report,key=lambda r:(-r["age_days"],r["category_id"],r["offering_id"]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.25.json"))
    p.add_argument("--search",default="");p.add_argument("--domain",default="");p.add_argument("--type",choices=sorted(TYPES))
    p.add_argument("--category",help="exact stable category ID")
    p.add_argument("--source-host",help="filter offerings by an exact citation hostname")
    p.add_argument("--availability",choices=sorted(AVAILABILITY|{"unrecorded"}),help="filter by documented customer access state")
    mode=p.add_mutually_exclusive_group()
    mode.add_argument("--evidence-review",type=iso_date,metavar="YYYY-MM-DD",help="list citation relations due for review on this date")
    p.add_argument("--review-days",type=int,help="minimum days since observation; default 90")
    mode.add_argument("--domain-delta",type=Path,help="compare named coverage and offerings in every domain")
    mode.add_argument("--type-grid",action="store_true",help="show mapping by domain and product, service, tool or resource")
    mode.add_argument("--overlap",nargs=2,metavar=("LEFT_ID","RIGHT_ID"),help="compare named offerings across two categories")
    mode.add_argument("--source-index",action="store_true",help="group offering evidence by exact citation host")
    mode.add_argument("--domain-coverage",action="store_true",help="show distinct offerings and missing category IDs by domain")
    mode.add_argument("--against",type=Path,help="compare this catalogue to an earlier JSON snapshot")
    mode.add_argument("--provider-matrix",action="store_true",help="group offering IDs by provider and category")
    mode.add_argument("--coverage",action="store_true",help="count named offerings by category")
    p.add_argument("--missing-only",action="store_true",help="show only categories without an offering; requires --coverage")
    mode.add_argument("--offerings",action="store_true",help="query named offering records rather than categories")
    p.add_argument("--format",choices=("json","csv","summary","evidence"),default="summary")
    args=p.parse_args()
    try:
        host=source_hostname(args.source_host) if args.source_host is not None else None
        if (host or args.availability or args.format=="evidence") and not args.offerings:
            raise ValueError("--source-host, --availability and evidence format require --offerings")
        if args.missing_only and not args.coverage:
            raise ValueError("--missing-only requires --coverage")
        if (args.coverage or args.provider_matrix or args.domain_coverage or args.source_index or args.type_grid) and args.format not in {"json","summary"}:
            raise ValueError("coverage and matrix views require json or summary")
        d=read_catalogue(args.catalogue)
        if args.review_days is not None and args.evidence_review is None:
            raise ValueError("--review-days requires --evidence-review")
        if args.evidence_review is not None:
            days = args.review_days if args.review_days is not None else 90
            if not 1 <= days <= 3650 or args.search or args.format not in {"json","summary"}:
                raise ValueError("--evidence-review requires 1–3650 review days and json or summary")
            entries = evidence_review(d,args.evidence_review,days,args.domain,args.type,args.category)
            result = {"review_on":args.evidence_review.isoformat(),"minimum_age_days":days,
                      "relations_due":len(entries),"offerings_due":len({x["offering_id"] for x in entries})}
            if args.format == "json":
                result["relations"] = entries
            print(json.dumps(result,indent=2,ensure_ascii=False))
            return 0
        if args.domain_delta is not None:
            if args.search or args.domain or args.type or args.category is not None or args.format not in {"summary","json"}:
                raise ValueError("--domain-delta compares whole snapshots and requires json or summary")
            r=domain_delta(read_catalogue(args.domain_delta),d)
            if args.format=="summary":
                r["domains"]=[{k:len(v) if isinstance(v,list) else v for k,v in x.items()} for x in r["domains"]]
            print(json.dumps(r,indent=2,ensure_ascii=False))
            return 0
        if args.overlap is not None:
            if args.search or args.domain or args.type or args.category is not None or args.format not in {"summary","json"}:
                raise ValueError("--overlap takes exact IDs and json or summary")
            r=overlap(d,*args.overlap)
            if args.format=="summary":
                r={k:len(v) if isinstance(v,list) else v for k,v in r.items()}
            print(json.dumps(r,indent=2,ensure_ascii=False))
            return 0
        if args.against is not None:
            if args.search or args.domain or args.type or args.category is not None or args.format not in {"summary","json"}:
                raise ValueError("--against compares whole snapshots and requires json or summary")
            report=snapshot_diff(read_catalogue(args.against),d)
            if args.format=="summary":
                report={k:{name:len(v) for name,v in value.items()} if isinstance(value,dict) else value
                        for k,value in report.items()}
            print(json.dumps(report,indent=2,ensure_ascii=False))
            return 0
        rows=select(d,"" if args.offerings else args.search,args.domain,args.type,args.category)
        if args.type_grid:
            grid=type_grid(rows,d["offerings"])
            if args.format=="summary":
                grid=[{**{k:v for k,v in row.items() if k!="unmapped_ids"},"unmapped":len(row["unmapped_ids"])} for row in grid]
            print(json.dumps(grid,indent=2,ensure_ascii=False))
            return 0
        if args.source_index:
            view=citation_index(rows,d["offerings"])
            if args.format=="summary":
                view=[{k:len(v) if isinstance(v,list) else v for k,v in group.items()} for group in view]
            print(json.dumps(view,indent=2,ensure_ascii=False))
            return 0
        if args.domain_coverage:
            result=domain_coverage(rows,d["offerings"])
            if args.format=="summary":
                result=[{**{k:v for k,v in row.items() if k!="missing_category_ids"},
                         "missing":len(row["missing_category_ids"])} for row in result]
            print(json.dumps(result,indent=2,ensure_ascii=False))
            return 0
        if args.provider_matrix:
            report=provider_matrix(rows,d["offerings"])
            if args.format=="summary":
                report.pop("providers")
            print(json.dumps(report,indent=2,ensure_ascii=False))
            return 0
        if args.coverage:
            report=coverage(rows,d["offerings"],args.missing_only)
            if args.format=="summary":
                report["listed_categories"]=len(report.pop("rows"))
            print(json.dumps(report,indent=2,ensure_ascii=False))
            return 0
        if args.offerings:
            ids={r["id"] for r in rows};terms=args.search.casefold().split()
            rows=[o for o in d["offerings"] if ids.intersection(o["category_ids"]) and all(t in (o["name"]+" "+o["provider"]).casefold() for t in terms)]
            if args.availability:
                rows=[o for o in rows if o.get("availability",{}).get("state","unrecorded")==args.availability]
            if host and args.format!="evidence":
                scoped = bool(args.category is not None or args.domain or args.type)
                rows=[o for o in rows if host in citation_hosts(o, ids.intersection(o["category_ids"]) if scoped else None)]
    except (OSError,ValueError,TypeError,RecursionError) as e:
        print(f"catalogue error: {e}",file=sys.stderr);return 2
    if args.format=="evidence":
        print(json.dumps(list(evidence_rows(rows,ids,host)),indent=2,ensure_ascii=False))
    elif args.format=="csv":
        w=csv.DictWriter(sys.stdout,fieldnames=("id","name","provider","observed_on","source_url") if args.offerings else ("id","domain","type","name"),extrasaction="ignore",lineterminator="\n")
        w.writeheader();w.writerows(rows)
    elif args.format=="json":print(json.dumps(rows,indent=2,ensure_ascii=False))
    elif args.offerings:print(json.dumps({"matching_offerings":len(rows)},indent=2))
    else:print(json.dumps({"matching_categories":len(rows),"matching_domains":len({r["domain"] for r in rows}),
                           "category_types":dict(Counter(r["type"] for r in rows)),"named_offerings":len(d["offerings"])},indent=2))
    return 0

if __name__=="__main__":sys.exit(main())
