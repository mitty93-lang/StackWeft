"""Offline evidence assembly and readiness gate grounded in local policy."""
import argparse,hashlib,json,re,sys
from pathlib import Path
H=re.compile("[a-f0-9]{64}")
F=re.compile("[A-Za-z0-9][A-Za-z0-9._-]{0,100}")
RULES={"provenance","disclosed_scope","heldout_report","source_reconciliation","external_validation","monitor_plan"}
ACCEPTED={
    "historical-study":{"provenance","disclosed_scope","heldout_report","source_reconciliation"},
    "expanded-pilot":RULES
}

def digest(blob):return hashlib.sha256(blob).hexdigest()
def read(p,anchor=None):
    if p.is_symlink() or not p.is_file():raise ValueError("missing regular evidence file")
    with p.open("rb") as f:b=f.read(8*1024*1024+1)
    if len(b)>8*1024*1024 or (anchor is not None and (not H.fullmatch(anchor) or digest(b)!=anchor)):raise ValueError("evidence byte pin mismatch or excessive size")
    return b
def clean(raw):
    def pairs(items):
        r={}
        for k,v in items:
            if k in r:raise ValueError("duplicate key")
            r[k]=v
        return r
    return json.loads(raw,object_pairs_hook=pairs)
def assess(manifest,folder,profile):
    if set(manifest)!={"schema","subject","claims"} or manifest["schema"]!="stackweft.docket.v1" or not F.fullmatch(manifest["subject"]):raise ValueError("invalid manifest")
    claims=manifest["claims"]
    if not isinstance(claims,dict) or not set(claims)<=RULES:raise ValueError("unknown control")
    checks={}
    seen=set()
    for tag in sorted(ACCEPTED[profile]):
        claim=claims.get(tag)
        if claim is None:checks[tag]={"state":"missing"};continue
        if set(claim)!={"file","sha256","reviewer","author","finding"} or not all(isinstance(claim[k],str) for k in claim):
            raise ValueError("invalid scoped claim fields")
        file=claim["file"]
        if not F.fullmatch(file) or file in seen or not H.fullmatch(claim["sha256"]):raise ValueError("unusable file id or duplicate evidence")
        seen.add(file)
        try:
            read(folder/file,claim["sha256"])
            if not F.fullmatch(claim["reviewer"]) or not F.fullmatch(claim["author"]) or claim["reviewer"]==claim["author"]:
                raise ValueError("separate declared author and reviewer required")
            if claim["finding"] not in ("accept","hold"):raise ValueError("invalid finding")
            checks[tag]={"state":"checked" if claim["finding"]=="accept" else "review-hold","file":file}
        except (OSError,ValueError) as ex:checks[tag]={"state":"held","reason":str(ex),"file":file}
    return {"subject":manifest["subject"],"profile":profile,"decision":"ready-for-review" if all(v["state"]=="checked" for v in checks.values()) else "hold",
            "checks":checks,"inventory_baseline_exists":bool(claims),"identity_attested":False}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path);p.add_argument("--sha256",required=True);p.add_argument("evidence",type=Path)
    p.add_argument("--profile",choices=tuple(ACCEPTED),required=True);a=p.parse_args()
    try:out=assess(clean(read(a.manifest,a.sha256)),a.evidence,a.profile)
    except (KeyError,TypeError,ValueError,OSError,AttributeError) as e:print("Input rejected:",e,file=sys.stderr);return 2
    print(json.dumps(out,indent=2,sort_keys=True))
    return int(out["decision"]=="hold")
if __name__=="__main__":sys.exit(main())
