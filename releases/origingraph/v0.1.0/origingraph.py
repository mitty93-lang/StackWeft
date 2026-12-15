"""Verify local StackWeft receipt/archive evidence against an external anchor."""
import argparse
import hashlib
import json
import os
import re
import stat
import sys
from datetime import datetime
from pathlib import Path

SHA = re.compile(r"[a-f0-9]{64}")
COMMIT = re.compile(r"[a-f0-9]{40}")
SLUG = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
SLOT = re.compile(r"[0-9]{8}T[0-9]{4}Z")
CAPS = 256 * 1024, 128 * 1024 * 1024

def load(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON field: " + key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=pairs)

def read_regular(path, cap, want_bytes=True):
    flags = os.O_RDONLY | os.O_NONBLOCK | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0)
    if path.is_symlink():
        raise ValueError("symlink refused")
    fd = os.open(path, flags)
    with os.fdopen(fd, "rb") as file:
        st = os.fstat(file.fileno())
        if not stat.S_ISREG(st.st_mode) or st.st_size > cap:
            raise ValueError("non-regular or oversized evidence")
        if want_bytes:
            data = file.read(cap+1)
            if len(data) > cap:
                raise ValueError("oversized evidence")
            return data
        h, size = hashlib.sha256(), 0
        for chunk in iter(lambda: file.read(65536), b""):
            size += len(chunk)
            if size > cap:
                raise ValueError("oversized evidence")
            h.update(chunk)
        return h.hexdigest(), size

def hashof(data):
    return hashlib.sha256(data).hexdigest()

def string(p, value):
    return isinstance(value, str) and bool(p.fullmatch(value))

def anchor(path, expected):
    raw = read_regular(path, CAPS[0])
    if not string(SHA, expected) or hashof(raw) != expected:
        raise ValueError("externally supplied ledger hash does not match")
    a = load(raw)
    if not isinstance(a, dict) or not 1 <= len(a) <= 500:
        raise ValueError("expected 1 to 500 pinned releases")
    slots = set()
    for name,pin in a.items():
        if (not string(SLUG,name) or not isinstance(pin,dict) or set(pin) != {"archive","receipt","slot","artifact"}
            or not string(SHA,pin["archive"]) or not string(SHA,pin["receipt"]) or not string(COMMIT,pin["artifact"])
            or not string(SLOT,pin["slot"])):
            raise ValueError("invalid ledger row: " + str(name))
        t = datetime.strptime(pin["slot"], "%Y%m%dT%H%MZ")
        if t.minute not in (5,35) or pin["slot"] in slots:
            raise ValueError("invalid or duplicate scheduled slot")
        slots.add(pin["slot"])
    return a

def audit(a, directory):
    outcomes, entities, activities, derived = {}, {}, {}, {}
    for name,pin in sorted(a.items()):
        result = {"archive_digest_matches": False, "lineage_verified": False}
        outcomes[name] = result
        try:
            zhash, length = read_regular(directory / (name + ".zip"), CAPS[1], False)
            if zhash != pin["archive"]:
                raise ValueError("archive digest mismatch")
            result["archive_digest_matches"] = True
            raw = read_regular(directory / ("paired-cycle-" + pin["slot"] + ".json"), CAPS[0])
            if hashof(raw) != pin["receipt"]:
                raise ValueError("receipt digest mismatch")
            d = load(raw)
            rel = d["release"]
            utc = datetime.strptime(pin["slot"], "%Y%m%dT%H%MZ").strftime("%Y-%m-%dT%H:%M:00Z")
            v = rel["version"]
            if not string(re.compile(r"[0-9]+\.[0-9]+\.[0-9]+"), v):
                raise ValueError("unsupported version")
            parts = (
                (d["schema"], "stackweft.release-receipt.v1", "receipt schema"),
                (d["scheduled_for"], utc, "UTC cycle"),
                (d["artifact_commit"], pin["artifact"], "artifact reference"),
                (rel["commit"], pin["artifact"], "index artifact commit"),
                (rel["id"], name, "release name"),
                (rel["source"], f"releases/{name}/v{v}", "source path"),
                (rel["zip"], f"releases/{name}/StackWeft-{name}-v{v}.zip", "archive path"),
                (rel["sha256"], zhash, "declared archive SHA-256"),
                (d["archive_bytes"], length, "declared archive length"),
            )
            for left,right,field in parts:
                if left != right:
                    raise ValueError(field + " mismatch")
            base = d["base_commit"]
            if not string(COMMIT,base) or base == pin["artifact"] or type(d["archive_bytes"]) is not int:
                raise ValueError("invalid parent reference or length")
            result["lineage_verified"] = True
            proof = "sw:receipt-"+name
            payload = "sw:release-"+name
            activity = "sw:slot-"+pin["slot"]
            entities[proof] = {"sw:sha256":pin["receipt"], "sw:artifactCommit":pin["artifact"], "sw:declaredBaseCommit":base}
            entities[payload] = {"sw:sha256":zhash, "sw:path":rel["zip"], "sw:bytes":length}
            activities[activity] = {"sw:scheduledFor":utc}
            derived["sw:record-"+name] = {"prov:generatedEntity":proof,"prov:usedEntity":payload,"prov:activity":activity}
        except (ValueError, OSError, KeyError, TypeError, AttributeError) as e:
            result["reason"] = e.strerror if isinstance(e,OSError) else str(e)
    return {
      "schema":"stackweft.origingraph.v1",
      "summary":{"examined":len(a),"checksum_baseline_accepted":sum(x["archive_digest_matches"] for x in outcomes.values()),
                 "anchored_lineage_accepted":sum(x["lineage_verified"] for x in outcomes.values())},
      "releases":outcomes,
      "prov_inspired":{"prefix":{"sw":"https://github.com/mitty93-lang/StackWeft#"},"entity":entities,
                       "activity":activities,"wasDerivedFrom":derived},
    }

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("ledger",type=Path)
    p.add_argument("--anchor-sha256",required=True)
    p.add_argument("evidence",type=Path)
    ns=p.parse_args()
    try:
        report=audit(anchor(ns.ledger,ns.anchor_sha256),ns.evidence)
    except (ValueError,OSError) as e:
        print("Input rejected:",e,file=sys.stderr)
        return 2
    print(json.dumps(report,sort_keys=True,indent=2))
    return int(report["summary"]["anchored_lineage_accepted"] != report["summary"]["examined"])

if __name__=="__main__":
    sys.exit(main())
