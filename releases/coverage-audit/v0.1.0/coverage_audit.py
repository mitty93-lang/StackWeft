"""Catalogue coverage audit. Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC."""
import argparse
from collections import defaultdict
import hashlib
import json
import re
from pathlib import Path
import sys
from urllib.parse import urlsplit

ATTRIBUTION = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"


MAX_BYTES = 16 * 1024 * 1024


def unique_object(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def validate(catalogue):
    if not isinstance(catalogue, dict) or catalogue.get("schema") != "stackweft.market-catalogue.v1":
        raise ValueError("unsupported catalogue schema")
    if not isinstance(catalogue.get("version"), str) or not re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+", catalogue["version"]):
        raise ValueError("invalid catalogue version")
    known = set()
    for kind, pattern in (("categories", r"SW-[0-9]{2}-[0-9]{2,}"), ("offerings", r"SWO-[0-9]{4,}")):
        rows = catalogue.get(kind)
        if not isinstance(rows, list):
            raise ValueError(f"expected a list for {kind}")
        ids = set()
        for row in rows:
            identifier = row.get("id") if isinstance(row, dict) else None
            if not isinstance(identifier, str) or not re.fullmatch(pattern, identifier) or identifier in ids:
                raise ValueError(f"invalid or duplicate ID in {kind}: {identifier!r}")
            ids.add(identifier)
            if kind == "categories":
                domain = row.get("domain")
                if not isinstance(domain, str) or not domain.strip():
                    raise ValueError(f"missing domain: {identifier}")
                known.add(identifier)
            else:
                refs = row.get("category_ids")
                if (not isinstance(refs, list) or not refs or
                    any(not isinstance(ref, str) or ref not in known for ref in refs) or
                    len(set(refs)) != len(refs)):
                    raise ValueError(f"invalid category references: {identifier}")
                source = row.get("source_url")
                if not isinstance(source, str) or not source or any(ord(ch) < 33 for ch in source):
                    raise ValueError(f"invalid source URL: {identifier}")
                url = urlsplit(source)
                if url.scheme != "https" or not url.hostname or url.username is not None:
                    raise ValueError(f"expected a public HTTPS source URL: {identifier}")
    return catalogue


def load(path):
    if not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("catalogue exceeds 16 MiB")
    return validate(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)), hashlib.sha256(raw).hexdigest()


def summarize(catalogue):
    categories = catalogue["categories"]
    offerings = catalogue["offerings"]
    covered = {identifier for item in offerings for identifier in item["category_ids"]}
    grouped = defaultdict(list)
    for category in categories:
        grouped[category["domain"]].append(category["id"])
    by_domain = []
    for domain, ids in sorted(grouped.items()):
        gaps = sorted(identifier for identifier in ids if identifier not in covered)
        by_domain.append(dict(domain=domain, categories=len(ids), mapped=len(ids)-len(gaps), gaps=gaps))
    return dict(categories=len(categories), offerings=len(offerings), mapped_categories=len(covered),
                domains=len(by_domain), mapped_domains=sum(d["mapped"] > 0 for d in by_domain),
                by_domain=by_domain)


def changes(current, baseline):
    result = {}
    for kind in ("categories", "offerings"):
        new = {r["id"]: r for r in current[kind]}
        old = {r["id"]: r for r in baseline[kind]}
        result["added_" + kind] = sorted(new.keys() - old.keys())
        result["removed_" + kind] = sorted(old.keys() - new.keys())
        result["changed_" + kind] = sorted(k for k in new.keys() & old.keys() if new[k] != old[k])
    return result


def audit(current, baseline=None):
    c, digest = load(current)
    report = dict(schema="stackweft.coverage-audit.v1", attribution=ATTRIBUTION,
                  current=dict(version=c["version"], sha256=digest, **summarize(c)))
    if baseline is not None:
        b, bdigest = load(baseline)
        report["baseline"] = dict(version=b["version"], sha256=bdigest, **summarize(b))
        report["changes"] = changes(c, b)
        metrics = ("categories", "offerings", "mapped_categories", "domains", "mapped_domains")
        report["delta"] = {k: report["current"][k] - report["baseline"][k] for k in metrics}
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("current", type=Path)
    p.add_argument("--baseline", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(audit(a.current, a.baseline), indent=2, sort_keys=True))
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        print(f"coverage audit failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
