"""Local connector inventory, exact-version review and publication readiness."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

MAX = 16 * 1024 * 1024
PAT = re.compile(r"[A-Za-z0-9_.@-]+/[A-Za-z0-9_.@/-]{1,160}")
VERSION = re.compile(r"[A-Za-z0-9.+_:-]{1,100}")
DIGEST = re.compile(r"[a-f0-9]{64}")
STATUSES = {"active","deprecated","deleted"}
KINDS = ("local_package","remote_transport")
META = "io.modelcontextprotocol.registry/official"

def canonical(obj):
    return (json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",",":"))+"\n").encode()

def sha(data):
    return hashlib.sha256(data).hexdigest()

def pairs(items):
    out = {}
    for k,v in items:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out

def load_regular(path, expected):
    if path.is_symlink() or not path.is_file():
        raise ValueError("must be a local regular file")
    with path.open("rb") as fh:
        raw = fh.read(MAX+1)
    if len(raw) > MAX or not DIGEST.fullmatch(expected) or sha(raw) != expected:
        raise ValueError("pin mismatch or input exceeds size bound")
    return json.loads(raw, object_pairs_hook=pairs)

def facts(page):
    registry = page["servers"]
    count = page["metadata"]["count"]
    if not isinstance(registry,list) or not 1 <= len(registry) <= 10000 or type(count) is not int or count != len(registry):
        raise ValueError("invalid official registry page count")
    results = []
    for r in registry:
        s,p = r["server"],r["_meta"][META]
        results.append({"name":s["name"],"version":s["version"],"status":p["status"],
                        "latest":p["isLatest"],"classes":sorted(k for k,source in
                          zip(KINDS,("packages","remotes")) if s.get(source))})
    return {"schema":"stackweft.metadata-registry.v1","rows":results}

def snapshot(obj):
    if not isinstance(obj,dict):
        raise ValueError("snapshot is not an object")
    if "servers" in obj:
        obj=facts(obj)
    if set(obj)!={"schema","rows"} or obj["schema"]!="stackweft.metadata-registry.v1":
        raise ValueError("wrong snapshot schema")
    rows=obj["rows"]
    if not isinstance(rows,list) or not 1 <= len(rows) <= 10000:
        raise ValueError("snapshot is empty or exceeds count bound")
    result={}
    latest=set()
    for r in rows:
        if set(r)!={"name","version","status","latest","classes"}:
            raise ValueError("unexpected factual row fields")
        name,v=r["name"],r["version"]
        if not isinstance(name,str) or len(name)>180 or not PAT.fullmatch(name) or ".." in name or "//" in name or name.endswith("/"):
            raise ValueError("invalid connector name")
        if not isinstance(v,str) or not VERSION.fullmatch(v) or r["status"] not in STATUSES or type(r["latest"]) is not bool:
            raise ValueError("invalid version or lifecycle fields")
        kinds=r["classes"]
        if not isinstance(kinds,list) or kinds != sorted(set(kinds)) or any(x not in KINDS for x in kinds):
            raise ValueError("invalid delivery classes")
        if (name,v) in result or (r["latest"] and name in latest):
            raise ValueError("duplicate version or conflicting latest")
        if r["latest"]:
            latest.add(name)
        result[name,v]=r
    return result

def exact_review(data):
    if set(data)!={"schema","approvals"} or data["schema"]!="stackweft.registry-review.v1":
        raise ValueError("invalid review document")
    result={}
    records=data["approvals"]
    if not isinstance(records,list) or not 1 <= len(records) <= 1000:
        raise ValueError("invalid approval count")
    for a in records:
        if set(a)!={"name","version","record_sha256","allowed_classes"}:
            raise ValueError("unexpected approval fields")
        k=a["name"],a["version"]
        kinds=a["allowed_classes"]
        if not isinstance(k[0],str) or len(k[0])>180 or not PAT.fullmatch(k[0]) or not isinstance(k[1],str) or not VERSION.fullmatch(k[1]):
            raise ValueError("invalid approved name/version")
        if k in result or not isinstance(a["record_sha256"],str) or not DIGEST.fullmatch(a["record_sha256"]):
            raise ValueError("duplicate approval or bad pin")
        if not isinstance(kinds,list) or not kinds or kinds!=sorted(set(kinds)) or any(x not in KINDS for x in kinds):
            raise ValueError("invalid reviewed delivery classes")
        result[k]=a
    return result

def evaluate(rows, reviews):
    approved,holds=[],[]
    baseline=0
    names={k[0] for k in reviews}
    for k in sorted(set(rows)|set(reviews)):
        r,a=rows.get(k),reviews.get(k)
        if r and k[0] in names and r["latest"]:
            baseline+=1
        if r is None:
            reason="approved-version-not-in-snapshot"
        elif r["status"]!="active":
            reason="not-active"
        elif not r["latest"]:
            reason="not-latest"
        elif a is None:
            reason="awaiting-exact-review"
        elif sha(canonical(r))!=a["record_sha256"]:
            reason="record-changed"
        elif not r["classes"] or not set(r["classes"])<=set(a["allowed_classes"]):
            reason="delivery-class-outside-review"
        else:
            approved.append(r)
            continue
        holds.append({"name":k[0],"version":k[1],"reason":reason})
    return {"schema":"stackweft.registry-catalogue.v1","summary":{"observed":len(rows), "latest_name_baseline":baseline,
           "reviewed_catalogue":len(approved), "held_rows":len(holds)},"catalogue":approved,"holds":holds}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("snapshot",type=Path)
    p.add_argument("--snapshot-sha256",required=True)
    x=p.add_subparsers(dest="action",required=True)
    x.add_parser("facts",help="export only factual name, version, lifecycle and class")
    review=x.add_parser("review")
    review.add_argument("approvals",type=Path);review.add_argument("--approvals-sha256",required=True)
    ns=p.parse_args()
    try:
        rows=snapshot(load_regular(ns.snapshot,ns.snapshot_sha256))
        if ns.action=="facts":
            result={"schema":"stackweft.metadata-registry.v1","rows":[rows[k] for k in sorted(rows)]}
        else:
            result=evaluate(rows,exact_review(load_regular(ns.approvals,ns.approvals_sha256)))
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as e:
        print("Input rejected:",e,file=sys.stderr);return 2
    print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=True))
    return 0

if __name__=="__main__":
    sys.exit(main())
