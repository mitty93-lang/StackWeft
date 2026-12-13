"""WeftGate: validate and stage append-only StackWeft catalogue proposals.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import unicodedata
from urllib.parse import urlsplit

from stackweft import unique,validate

CREDIT="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ID=re.compile(r"SWO-(\d{4,8})",re.ASCII)
VERSION=re.compile(r"(\d+)\.(\d+)\.(\d+)",re.ASCII)
MAX=16*1024*1024
REQUIRED={"id","name","provider","category_ids","source_url","capability_sources","observed_on"}


def read_file(path):
    with Path(path).open("rb") as f:
        b=f.read(MAX+1)
    if len(b)>MAX:
        raise ValueError("Input exceeds 16 MiB.")
    return b


def public_url(value):
    if not isinstance(value,str) or any(c.isspace() for c in value) or len(value)>1000:
        raise ValueError("Invalid source URL.")
    p=urlsplit(value)
    if p.scheme!="https" or p.port not in (443,None) or not p.hostname or p.username is not None or p.password is not None:
        raise ValueError("Use public HTTPS source URLs without embedded credentials.")
    return p.hostname.lower(),p.path.rstrip("/") or "/",p.query,p.fragment


def normalized(value):
    if not isinstance(value,str) or not value.strip() or len(value)>240 or not value.isprintable():
        raise ValueError("Provide a printable provider and offering name.")
    return " ".join(unicodedata.normalize("NFKC",value).casefold().split())


def digest(b):
    return hashlib.sha256(b).hexdigest()


def canonical(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")


def inspect_plan(current,proposal,strict_domains=False):
    d=validate(json.loads(current,object_pairs_hook=unique))
    p=json.loads(proposal,object_pairs_hook=unique)
    if not isinstance(p,list) or not 1<=len(p)<=1000:
        raise ValueError("Proposal requires 1–1000 offering records.")
    version=VERSION.fullmatch(d.get("version",""))
    if not version:
        raise ValueError("Base requires a numeric three-part version.")
    next_version=f"{version[1]}.{version[2]}.{int(version[3])+1}"
    identifiers={r["id"] for r in d["offerings"]}
    if any(not ID.fullmatch(k) for k in identifiers):
        raise ValueError("Current catalogue has an invalid offering ID.")
    last=max((int(ID.fullmatch(k)[1]) for k in identifiers),default=0)
    urls={public_url(r["source_url"]) for r in d["offerings"]}
    names={(normalized(r["provider"]),normalized(r["name"])) for r in d["offerings"]}
    domains={r["id"]:r["domain"] for r in d["categories"]}
    kinds={r["id"]:r["type"] for r in d["categories"]}
    used_ids=set();count=Counter();types=set(); problems=[]
    for index,row in enumerate(p,1):
        try:
            if not isinstance(row,dict) or not REQUIRED<=set(row)<=REQUIRED|{"availability"}:
                raise ValueError("Incomplete offering fields or unknown data fields.")
            rid=row["id"]
            if not isinstance(rid,str) or not ID.fullmatch(rid) or rid!=f"SWO-{last+index:04d}":
                raise ValueError("Proposal IDs must continue the catalogue sequence in the given order.")
            if rid in identifiers or rid in used_ids:
                raise ValueError("Offering ID already exists.")
            used_ids.add(rid)
            name=(normalized(row["provider"]),normalized(row["name"]))
            source=public_url(row["source_url"])
            if name in names:
                raise ValueError("Offering name already exists for this provider.")
            if source in urls:
                raise ValueError("Primary source URL already exists.")
            if not isinstance(row["capability_sources"],dict):
                raise ValueError("Each category requires its own citation.")
            for link in row["capability_sources"].values():
                public_url(link)
            # Reuse canonical per-row validation without scanning historical offerings per proposal.
            validate({**d,"offerings":[row]})
            hit={domains[c] for c in row["category_ids"]}
            if strict_domains and len(hit)!=1:
                raise ValueError("Each record must cover one domain in a complete round.")
            count.update(hit)
            types.update(kinds[c] for c in row["category_ids"])
            names.add(name);urls.add(source)
        except (KeyError,TypeError,ValueError) as e:
            problems.append({"row":index,"error":str(e)})
    registered=set(domains.values())
    if strict_domains and (set(count)!=registered or any(n!=1 for n in count.values()) or types!=set(kinds.values())):
        problems.append({"row":None,"error":"Round requires exactly one valid offering per live domain and all four types."})
    report={"attribution":CREDIT,"base_sha256":digest(current),"proposal_sha256":digest(proposal),
            "candidate_version":next_version,"results":dict(sorted(count.items())),
            "types":sorted(types),"errors":problems,"accepted":not problems}
    merged=None if problems else canonical({**d,"version":next_version,"offerings":[*d["offerings"],*p]})
    if merged is not None:
        report["candidate_sha256"]=digest(merged)
    return report,merged


def save_new(output,data):
    target=Path(output).absolute()
    with tempfile.TemporaryDirectory(prefix=".weftgate-",dir=target.parent) as tmp:
        candidate=Path(tmp)/"candidate"
        candidate.write_bytes(data)
        os.link(candidate,target)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("current");p.add_argument("proposal")
    p.add_argument("--full-round",action="store_true")
    p.add_argument("--write-candidate")
    a=p.parse_args()
    try:
        report,candidate=inspect_plan(read_file(a.current),read_file(a.proposal),a.full_round)
        if a.write_candidate and candidate is not None:
            save_new(a.write_candidate,candidate)
        print(canonical(report).decode(),end="")
    except (OSError,ValueError,TypeError,KeyError,RecursionError) as e:
        p.exit(2,"weftgate: "+str(e)+"\n")
    return int(candidate is None)


if __name__=="__main__":
    sys.exit(main())
