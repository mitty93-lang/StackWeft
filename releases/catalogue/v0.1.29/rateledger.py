"""RateLedger bills measured counters against explicit versioned rates offline.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import defaultdict
from decimal import Decimal, ROUND_CEILING, localcontext
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

ATTR="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
KEY=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}")
DEC=re.compile(r"(?:0|[1-9][0-9]{0,13})(?:\.[0-9]{1,12})?")
CUR=re.compile(r"[A-Z]{3}")
UNITS={"vcpu_second","gib_second","request","input_token","output_token"}
MAX=4*1024*1024

def require(check, message):
    if not check: raise ValueError(message)

def one_key(pairs):
    result={}
    for k,v in pairs:
        require(k not in result,"duplicate JSON member: "+k)
        result[k]=v
    return result

def load(path):
    with Path(path).open("rb") as f:
        b=f.read(MAX+1)
    require(len(b)<=MAX,"JSON size limit exceeded")
    return json.loads(b,object_pairs_hook=one_key),hashlib.sha256(b).hexdigest()

def fields(obj,expected):
    require(isinstance(obj,dict) and set(obj)==set(expected.split()),"unexpected or missing fields")

def amount(text,name):
    require(isinstance(text,str) and DEC.fullmatch(text) is not None,"invalid decimal "+name)
    return Decimal(text)

def key(s):
    require(isinstance(s,str) and KEY.fullmatch(s) is not None,"invalid identifier")
    return s

def safe_link(s):
    require(isinstance(s,str) and s.isascii() and 0<len(s)<=500 and not any(c.isspace() or c=="\\" for c in s),"invalid source URL")
    v=urlsplit(s)
    require(v.scheme=="https" and v.hostname and v.username is None and v.password is None and v.port in (None,443),"expected HTTPS source")
    return s

def show(d):
    s=format(d,"f")
    return s.rstrip("0").rstrip(".") if "." in s else s

def compile_rates(deck):
    fields(deck,"schema rates")
    require(deck["schema"]=="stackweft.rates.v1","invalid rate schema")
    require(isinstance(deck["rates"],list) and 1<=len(deck["rates"])<=2000,"invalid rate count")
    rates={}
    for row in deck["rates"]:
        fields(row,"sku unit currency unit_price price_basis increment source")
        sku=key(row["sku"])
        require(sku not in rates,"duplicate SKU "+sku)
        require(isinstance(row["unit"],str) and row["unit"] in UNITS,"invalid rate unit")
        require(isinstance(row["currency"],str) and CUR.fullmatch(row["currency"]),"invalid currency")
        price=amount(row["unit_price"],"unit_price")
        basis=amount(row["price_basis"],"price_basis")
        increment=amount(row["increment"],"increment")
        require(basis>0 and increment>0,"nonpositive tariff divisor or increment")
        require(basis.normalize().as_tuple().digits==(1,),"price_basis must be a power of ten")
        rates[sku]=(row["unit"],row["currency"],price,basis,increment,safe_link(row["source"]))
    return rates

def settle(deck, usage, group_caps):
    rates=compile_rates(deck)
    fields(usage,"schema events")
    require(usage["schema"]=="stackweft.metered-usage.v1","invalid usage schema")
    require(isinstance(usage["events"],list) and 1<=len(usage["events"])<=25000,"invalid event count")
    grouped=defaultdict(lambda:[Decimal(0),Decimal(0),Decimal(0),0])
    total=defaultdict(Decimal); seen={}; replay=0
    with localcontext() as ctx:
        ctx.prec=60
        for event in usage["events"]:
            fields(event,"event_id group sku unit quantity")
            eid,group,sku=map(key,(event["event_id"],event["group"],event["sku"]))
            require(sku in rates,"unknown tariff "+sku)
            unit,cur,price,basis,inc,source=rates[sku]
            require(event["unit"]==unit,"counter unit mismatch for "+sku)
            q=amount(event["quantity"],"quantity")
            comparable=(group,sku,q)
            if eid in seen:
                require(seen[eid]==comparable,"conflicting duplicate event "+eid)
                replay+=1; continue
            seen[eid]=comparable
            # Decimal context and power-of-ten basis keep this calculation exact for allowed input bounds.
            billed=(q/inc).to_integral_value(rounding=ROUND_CEILING)*inc
            cost=(billed/basis)*price
            rec=grouped[group,sku];rec[0]+=q;rec[1]+=billed;rec[2]+=cost;rec[3]+=1
            total[group,cur]+=cost
    records=[]
    for (group,sku),(measured,billed,cost,n) in sorted(grouped.items()):
        unit,cur,_,_,_,source=rates[sku]
        records.append(dict(group=group,sku=sku,unit=unit,measured_units=show(measured),billed_units=show(billed),
                            estimated_charge=show(cost),currency=cur,events=n,rate_source=source))
    caps=[]
    for k,ceiling in sorted(group_caps.items()):
        require(k in total,"budget applies to unknown group and currency")
        group,cur=k
        caps.append(dict(group=group,currency=cur,limit=show(ceiling),actual=show(total[k]),passed=total[k]<=ceiling))
    return dict(schema="stackweft.rateledger.v1",attribution=ATTR,distinct_events=len(seen),identical_replays=replay,
                usage_by_group_and_sku=records,totals=[dict(group=g,currency=c,charge=show(n)) for (g,c),n in sorted(total.items())],
                budgets=caps,passed=all(x["passed"] for x in caps))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rates");p.add_argument("usage")
    p.add_argument("--budget",nargs=3,action="append",default=[],metavar=("GROUP","CURRENCY","AMOUNT"))
    a=p.parse_args(argv)
    try:
        d,dh=load(a.rates); u,uh=load(a.usage)
        caps={}
        for g,c,n in a.budget:
            g=key(g);require(CUR.fullmatch(c),"invalid budget currency")
            require((g,c) not in caps,"duplicate budget")
            caps[g,c]=amount(n,"budget")
        out=settle(d,u,caps)
        out["rates_sha256"]=dh;out["usage_sha256"]=uh
        print(json.dumps(out,sort_keys=True,separators=(",",":"),allow_nan=False))
        return 0 if out["passed"] else 2
    except (OSError,ValueError,RecursionError) as exc:
        print(f"rateledger: {exc}",file=sys.stderr);return 1

if __name__=="__main__":
    sys.exit(main())
