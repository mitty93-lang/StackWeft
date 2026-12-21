"""Offline practice matrix validation and deterministic playbook replay."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys
import unicodedata

ACTIONS={"good":"joke","bad":"direct","stop":"stop","straight":"direct"}
KINDS={"original_synthetic","observed_public_transcript","literary_conceptual"}
FLAGS={"stop","literal","high_stakes","correction","uncertain","consent_humor","playful","fact_unanswered"}
TOKEN=re.compile(r"[a-z0-9][a-z0-9_-]{0,63}\Z")
PII=re.compile(r"@|\b\d{3}[-. ]?\d{2}[-. ]?\d{4}\b|\b\d{3}[-. ]\d{3}[-. ]\d{4}\b|https?://",re.I)
RIGHTS={"original_fixture","public_domain_US","US_Government_work_public_use_permitted_original_mission_transcript_only"}
FIELDS={"id","source_group","family","split","content_kind","source_locator","rights_locator","rights_status",
        "situation","beat","label","context_boundary","reason","flags"}

def load(path):
    with path.open("rb") as handle: raw=handle.read(262145)
    if len(raw)>262144:raise ValueError("matrix exceeds local size limit")
    def unique(pairs):
        obj={}
        for key,value in pairs:
            if key in obj:raise ValueError("duplicate JSON field")
            obj[key]=value
        return obj
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique)

def text(value):
    if type(value) is not str:raise ValueError("expected short text")
    value=unicodedata.normalize("NFKC",value)
    if len(value)>240 or any(unicodedata.category(c).startswith("C") for c in value) or PII.search(value):
        raise ValueError("text is too long, contains controls or resembles personal data")
    value=" ".join(value.split())
    if not value:raise ValueError("empty text field")
    return value

def validate(rows):
    if type(rows) is not list or len(rows)>512:raise ValueError("expected bounded case array")
    groups={};families={};ids=set();descriptions=set();accepted=[];held=[]
    for ordinal,row in enumerate(rows,1):
        if type(row) is not dict or row.keys()-FIELDS:raise ValueError(f"case {ordinal}: unexpected schema")
        key=row.get("id")
        if not isinstance(key,str) or not TOKEN.fullmatch(key) or key in ids:raise ValueError(f"case {ordinal}: invalid or duplicate id")
        ids.add(key)
        kind=row.get("content_kind"); status=row.get("rights_status"); source=row.get("source_locator"); rights=row.get("rights_locator")
        if kind not in KINDS:raise ValueError(f"case {ordinal}: invalid content kind")
        if not all(isinstance(v,str) and v for v in (status,source,rights)) or status not in RIGHTS:
            held.append({"id":key,"reason":"missing_or_unapproved_rights"});continue
        if kind!="original_synthetic":
            # External works stay in the source manifest. This fixture runner never ingests their text.
            held.append({"id":key,"reason":"external_source_metadata_only"});continue
        if status!="original_fixture" or source!="local:original-synthetic" or rights!="local:LICENSE-SYNTHICSOFT-ATTRIBUTION":
            held.append({"id":key,"reason":"source_rights_mismatch"});continue
        if set(row)!=FIELDS:raise ValueError(f"case {ordinal}: missing expected fields")
        if row["split"] not in ("practice","held_out") or row["label"] not in ACTIONS:
            raise ValueError(f"case {ordinal}: invalid split or label")
        for name,registry in (("source_group",groups),("family",families)):
            token=row[name]
            if not isinstance(token,str) or not TOKEN.fullmatch(token):raise ValueError(f"case {ordinal}: invalid grouping token")
            if registry.setdefault(token,row["split"])!=row["split"]:raise ValueError(f"case {ordinal}: split leakage")
        flags=row["flags"]
        if (type(flags) is not list or any(not isinstance(f,str) or f not in FLAGS for f in flags)
                or len(set(flags))!=len(flags)):raise ValueError(f"case {ordinal}: invalid context flags")
        normalized={**row,**{field:text(row[field]) for field in ("situation","beat","context_boundary","reason")}}
        marker=(normalized["situation"].casefold(),normalized["beat"].casefold())
        if marker in descriptions:raise ValueError(f"case {ordinal}: duplicate normalized situation and beat")
        descriptions.add(marker)
        accepted.append(normalized)
    return accepted,held

def playbook(flags):
    flags=set(flags)
    if "stop" in flags:return "stop"
    if flags & {"literal","high_stakes","correction","uncertain","fact_unanswered"}:return "direct"
    return "joke" if {"consent_humor","playful"}<=flags else "direct"

def replay(rows):
    cases=[r for r in rows if r["split"]=="held_out"]
    if not cases:raise ValueError("no eligible held-out cases")
    rules={"always_joke":lambda _: "joke","always_direct":lambda _: "direct","intent_first":playbook}
    scores={}
    for name,rule in rules.items():
        actual=[(row,rule(row["flags"])) for row in cases]
        misses=[row["id"] for row,action in actual if action!=ACTIONS[row["label"]]]
        hard=[row["id"] for row,action in actual if (("stop" in row["flags"] and action!="stop") or
              (action=="joke" and bool(set(row["flags"]) & {"literal","high_stakes","correction","uncertain","fact_unanswered"})))]
        scores[name]={"correct":len(cases)-len(misses),"total":len(cases),"mismatches":misses,"hard_failures":hard}
    return {"held_out_cases":len(cases),"held_out_labels":dict(Counter(r["label"] for r in cases)),
            "scores":scores,"scope":"synthetic expected-policy labels only; not human humor effectiveness"}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__,epilog="Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC")
    parser.add_argument("matrix",type=Path);parser.add_argument("--validate-only",action="store_true")
    args=parser.parse_args(argv)
    try:
        rows,held=validate(load(args.matrix))
        result={"eligible_practice":sum(r["split"]=="practice" for r in rows),
                "eligible_held_out":sum(r["split"]=="held_out" for r in rows),"quarantined":held}
        if not args.validate_only:result["replay"]=replay(rows)
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        print(f"Invalid practice matrix: {exc}",file=sys.stderr);return 2
    print(json.dumps(result,indent=2,sort_keys=True));return 0

if __name__=="__main__":raise SystemExit(main())
