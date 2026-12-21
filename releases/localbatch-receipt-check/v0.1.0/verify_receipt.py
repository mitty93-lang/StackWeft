"""Verify a LocalBatch v0.1.0 result against independent batch and model metadata."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

LIMIT = 16 * 1024 * 1024
ID = re.compile(r"[a-z0-9][a-z0-9_.-]{0,63}")
HASH = re.compile(r"[0-9a-f]{64}")
ADAPTERS = {"weightvault-f64-v1", "sparseloom-json-v1"}

def unique(items):
    d = {}
    for k, v in items:
        if k in d:
            raise ValueError("duplicate JSON member")
        d[k] = v
    return d

def invalid_constant(value):
    raise ValueError("non-finite JSON value")

def read(path):
    with Path(path).open("rb") as f:
        raw = f.read(LIMIT+1)
    if len(raw) > LIMIT:
        raise ValueError("file too large")
    return raw, json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)

def canon(x):
    return (json.dumps(x, sort_keys=True, ensure_ascii=True, indent=2, allow_nan=False)+"\n").encode()

def sha(b):
    return hashlib.sha256(b).hexdigest()

def verify(a):
    if not all(ID.fullmatch(k) for k in (a.job, a.model, a.version)) or not HASH.fullmatch(a.pin):
        raise ValueError("invalid expected identity or pin")
    raw, manifest = read(a.manifest)
    if sha(raw) != a.pin or not isinstance(manifest,dict):
        raise ValueError("model manifest does not match supplied pin")
    provenance, adapter = manifest.get("provenance_sha256"), manifest.get("adapter")
    if not isinstance(provenance,str) or not HASH.fullmatch(provenance) or not isinstance(adapter,str) or adapter not in ADAPTERS:
        raise ValueError("unsupported pinned manifest")
    _, batch = read(a.batch)
    _, payload = read(a.result)
    if not isinstance(batch,dict) or set(batch)!={"rows"} or not isinstance(batch["rows"],list) or not 1 <= len(batch["rows"]) <= 1000:
        raise ValueError("invalid input envelope")
    if not isinstance(payload,dict) or set(payload)!={"receipt","result"} or not isinstance(payload["receipt"],dict):
        raise ValueError("invalid result envelope")
    expected = dict(job=a.job, model=a.model, version=a.version,
        input_sha256=sha(canon(batch)), result_sha256=sha(canon(payload["result"])),
        model_manifest_sha256=a.pin, data_source_sha256=provenance,
        rows=len(batch["rows"]), adapter=adapter, status="complete")
    observed=payload["receipt"]
    if set(observed)!=set(expected) or any(type(observed[k]) is not type(v) or observed[k]!=v for k,v in expected.items()):
        raise ValueError("receipt fields do not match independent inputs")
    return {"receipt_consistent":True,"job":a.job,"model":a.model,"version":a.version,"rows":expected["rows"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ("result","batch","manifest","job","model","version","pin"):
        p.add_argument("--"+key, required=True)
    try:
        print(json.dumps(verify(p.parse_args()),sort_keys=True))
        return 0
    except (OSError,ValueError,RecursionError) as e:
        print(str(e),file=sys.stderr)
        return 2

if __name__=="__main__":
    raise SystemExit(main())
