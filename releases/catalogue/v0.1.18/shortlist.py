"""Build a provider shortlist with evidence for every match.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import sys
from stackweft import unique,validate

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


def rank(snapshot, wanted, minimum):
    cats={c["id"]:c for c in snapshot["categories"]}
    if not 1<=len(wanted)<=30 or len(set(wanted))!=len(wanted) or not set(wanted)<=cats.keys():
        raise ValueError("supply 1 to 30 distinct known category IDs")
    if not 1<=minimum<=len(wanted):
        raise ValueError("minimum must be between 1 and the number of requirements")
    covered={}
    for record in snapshot["offerings"]:
        # Record names are not inferred aliases; only exact provider labels group together.
        for cat in set(record["category_ids"])&set(wanted):
            related=covered.setdefault(record["provider"],{}).setdefault(cat,[])
            related.append({"id":record["id"],"name":record["name"],"observed_on":record["observed_on"],
                            "source":record.get("capability_sources",{}).get(cat,record["source_url"])})
    entries=[]
    for provider, seen in covered.items():
        if len(seen)<minimum:continue
        matches=[{"category_id":c,"offerings":sorted(seen[c],key=lambda m:m["id"])} for c in wanted if c in seen]
        missing=[c for c in wanted if c not in seen]
        entries.append({"provider":provider,"covered":len(matches),"missing":missing,"matches":matches})
    entries.sort(key=lambda row:(-row["covered"],row["provider"].casefold(),row["provider"]))
    uncovered=[c for c in wanted if not any(c in v for v in covered.values())]
    return {"schema_version":1,"catalogue_version":snapshot["version"],"minimum":minimum,
            "requested":[{"id":c,"name":cats[c]["name"],"type":cats[c]["type"]} for c in wanted],
            "unmapped_requirements":uncovered,"providers":entries}


def csv_text(s):
    if isinstance(s,str) and s.lstrip().startswith(("=","+","-","@")):
        return "'"+s
    return s


def main():
    print(ATTR,file=sys.stderr)
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("categories",nargs="+")
    p.add_argument("--min-covered",type=int,default=1)
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.18.json"))
    p.add_argument("--format",choices=("json","csv"),default="json")
    a=p.parse_args()
    try:
        with a.catalogue.open("rb") as f: b=f.read(8*1024*1024+1)
        if len(b)>8*1024*1024:raise ValueError("catalogue exceeds 8 MiB")
        r=rank(validate(json.loads(b,object_pairs_hook=unique)),a.categories,a.min_covered)
        r["catalogue_sha256"]=hashlib.sha256(b).hexdigest()
    except (ValueError,TypeError,OSError,RecursionError) as ex:
        p.exit(2,f"{ex}\n")
    if a.format=="json":
        print(json.dumps(r,ensure_ascii=False,indent=2))
    else:
        w=csv.writer(sys.stdout,lineterminator="\n")
        w.writerow(("provider","covered","missing_categories","matched_category","offering_id","offering_name","observed_on","source_url","catalogue_sha256"))
        for row in r["providers"]:
            for match in row["matches"]:
                for o in match["offerings"]:
                    w.writerow(map(csv_text,(row["provider"],row["covered"],";".join(row["missing"]),match["category_id"],
                                              o["id"],o["name"],o["observed_on"],o["source"],r["catalogue_sha256"])))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
