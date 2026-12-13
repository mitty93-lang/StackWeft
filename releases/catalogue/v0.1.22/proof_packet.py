"""Market evidence handoff, SW-15-06. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

from stackweft import validate

SCHEMA = "stackweft.offering-proof.v1"
ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ID = re.compile(r"SWO-[0-9]{4,8}\Z")


def read(p):
    def unique(items):
        row={}
        for k,v in items:
            if k in row:
                raise ValueError(f"Duplicate JSON key: {k}")
            row[k]=v
        return row
    with p.open("rb") as f:
        b=f.read(8_000_001)
    if len(b)>8_000_000:
        raise ValueError("Input exceeds 8 MB")
    return b,json.loads(b,object_pairs_hook=unique)


def payload(cat, ids):
    validate(cat)
    if not isinstance(ids,list) or not 1<=len(ids)<=100 or any(not isinstance(i,str) or not ID.fullmatch(i) for i in ids):
        raise ValueError("Select 1–100 offering IDs in SWO-0000 format")
    if len(set(ids))!=len(ids):
        raise ValueError("Offering IDs must be unique")
    by_id={r["id"]:r for r in cat["offerings"]}
    categories={r["id"]:r for r in cat["categories"]}
    if missing:=sorted(set(ids)-set(by_id)):
        raise ValueError("Unknown offering IDs: "+", ".join(missing))
    rows=[]
    for id_ in sorted(ids):
        r=by_id[id_]
        citations=[]
        for k in sorted(r["category_ids"]):
            c=categories[k]
            citations.append(dict(id=k,domain=c["domain"],category=c["name"],kind=c["type"],
                                  url=r.get("capability_sources",{}).get(k,r["source_url"])))
        rows.append(dict(id=id_,name=r["name"],provider=r["provider"],observed_on=r["observed_on"],
                         url=r["source_url"],citations=citations))
    return rows


def create(raw,cat,ids):
    return dict(schema=SCHEMA,catalogue_version=cat["version"],source_sha256=hashlib.sha256(raw).hexdigest(),
                attribution=ATTR,offerings=payload(cat,ids))


def compare(raw,cat,packet):
    if not isinstance(packet,dict) or packet.get("schema")!=SCHEMA or not isinstance(packet.get("offerings"),list):
        raise ValueError("Unsupported packet schema")
    rows=packet["offerings"]
    if not 1<=len(rows)<=100 or any(not isinstance(r,dict) or "id" not in r for r in rows):
        raise ValueError("Invalid packet rows")
    expected=create(raw,cat,[r["id"] for r in rows])
    source=packet==expected
    return {"verified":source,"expected_source_sha256":expected["source_sha256"],
            "catalogue_version":expected["catalogue_version"],"selected_offerings":len(rows)}


def output(path,b):
    # Stage all bytes first, then publish without overwriting any caller file.
    fd,name=tempfile.mkstemp(prefix=".stackweft-packet-",dir=path.parent)
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(b)
        os.link(name,path)
    finally:
        os.unlink(name)


def main(argv=None):
    p=argparse.ArgumentParser(description="Build and verify standalone catalogue evidence packets")
    p.add_argument("--catalogue",type=Path,default=Path(__file__).with_name("catalogue-v0.1.22.json"))
    sub=p.add_subparsers(dest="mode",required=True)
    ex=sub.add_parser("create");ex.add_argument("ids",nargs="+");ex.add_argument("--out",type=Path,required=True)
    vf=sub.add_parser("verify");vf.add_argument("packet",type=Path)
    a=p.parse_args(argv)
    try:
        raw,cat=read(a.catalogue)
        if a.mode=="create":
            result=create(raw,cat,a.ids)
            output(a.out,(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False)+"\n").encode())
            print(json.dumps({"file":str(a.out),"offerings":len(result["offerings"])},sort_keys=True))
            return 0
        _,packet=read(a.packet)
        result=compare(raw,cat,packet)
        print(json.dumps(result,sort_keys=True))
        return 0 if result["verified"] else 1
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f"proof_packet: {e}",file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
