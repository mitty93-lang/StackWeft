"""QuoteWeaver minimum-cost category coverage. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse,hashlib,json,sys
from pathlib import Path
from stackweft import validate,valid_url
from proof_packet import read

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"

def plan(catalogue,scenario):
    validate(catalogue)
    qs=scenario.get("quotes") if isinstance(scenario,dict) else None
    if not isinstance(scenario,dict) or set(scenario)!={"budget","unit","requirements","quotes"} or not isinstance(qs,list) or not 1<=len(qs)<=100:
        raise ValueError("Supply an exact scenario with 1–100 source-backed quotes")
    budget=scenario["budget"]
    unit=scenario["unit"]
    requirements=scenario["requirements"]
    if type(budget) is not int or not 0<=budget<=10**12 or not isinstance(unit,str) or not 1<=len(unit.strip())<=40:
        raise ValueError("Invalid integer budget or cost unit")
    objects={r["id"]:r for r in catalogue["offerings"]}
    categories={r["id"] for r in catalogue["categories"]}
    if (not isinstance(requirements,list) or not 1<=len(requirements)<=16 or
        any(not isinstance(x,str) or x not in categories for x in requirements) or len(set(requirements))!=len(requirements)):
        raise ValueError("Choose 1–16 unique existing categories")
    requirements=sorted(requirements)
    pos={x:1<<i for i,x in enumerate(requirements)}
    quotes={}
    for q in qs:
        if not isinstance(q,dict) or set(q)!={"id","cost","source"} or not isinstance(q["id"],str) or q["id"] not in objects or q["id"] in quotes:
            raise ValueError("Each quote needs a distinct existing offering ID, cost and source")
        if type(q["cost"]) is not int or not 0<=q["cost"]<=10**12 or not valid_url(q["source"]):
            raise ValueError("Each quote needs a nonnegative integer cost and an HTTPS evidence link")
        quotes[q["id"]]=q
    # Each state retains the optimal (cost, number of items, ordered IDs) for this exact coverage mask.
    best={0:(0,0,())}
    for k in sorted(quotes):
        q=quotes[k];cost=q["cost"]
        mask=sum(pos.get(x,0) for x in objects[k]["category_ids"])
        if not mask or cost>budget:
            continue
        for m,p in list(best.items()):
            combined=m|mask
            if combined==m:
                continue
            candidate=(p[0]+cost,p[1]+1,p[2]+(k,))
            if candidate[0]<=budget and (combined not in best or candidate<best[combined]):
                best[combined]=candidate
    m,state=min(best.items(),key=lambda x:(-x[0].bit_count(),*x[1]))
    selected=[]
    covered=[x for x in requirements if m&pos[x]]
    for k in state[2]:
        row=objects[k]
        ids=[i for i in covered if i in row["category_ids"]]
        selected.append(dict(id=k,offering=row["name"],provider=row["provider"],category_ids=ids,cost=quotes[k]["cost"],
                  quote_source=quotes[k]["source"],catalogue_sources={i:row.get("capability_sources",{}).get(i,row["source_url"]) for i in ids}))
    return dict(schema="stackweft.quote-weaver.v1",attribution=ATTR,catalogue_version=catalogue["version"],
        selection_state="complete" if len(covered)==len(requirements) else "partial",budget=budget,unit=unit,
        total_cost=state[0],requirements=covered,uncovered=[x for x in requirements if x not in covered],selected=selected)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("scenario",type=Path)
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.25.json"))
    a=p.parse_args()
    try:
        cat_raw,cat=read(a.catalogue);sc_raw,sc=read(a.scenario)
        result=plan(cat,sc)
        result["catalogue_sha256"]=hashlib.sha256(cat_raw).hexdigest()
        result["scenario_sha256"]=hashlib.sha256(sc_raw).hexdigest()
        print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
        return 0 if result["selection_state"]=="complete" else 1
    except (ValueError,KeyError,TypeError,OSError,RecursionError) as e:p.exit(2,f"quote_weaver: {e}\n")

if __name__=="__main__":
    sys.exit(main())
