#!/usr/bin/env python3
"""Validate, compare and render versioned static text templates without execution."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

LIMIT = 256 * 1024
MAX_BODY = 64_000
MAX_OUTPUT = 512_000
NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}\Z")
ID = re.compile(r"[a-z][a-z0-9-]{0,63}\Z")
VERSION = re.compile(r"(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\Z")
HASH = re.compile(r"[a-f0-9]{64}\Z")
SLOT = re.compile(r"\{\{[ \t]*([A-Za-z][A-Za-z0-9_]{0,63})[ \t]*\}\}")
DELIMITER = re.compile(r"\{\{|\}\}")


def digest(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",",":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def text(obj, label, max_len):
    if not isinstance(obj,str) or len(obj) > max_len:
        raise ValueError(f"{label}: expected a string of at most {max_len} characters")
    obj.encode("utf-8")
    return obj


def slots(body):
    """Separate literal spans from named slots; malformed braces are errors."""
    end = 0
    for match in SLOT.finditer(body):
        left = body[end:match.start()]
        if DELIMITER.search(left) or left.endswith("{") or (
                match.end() < len(body) and body[match.end()] == "}"):
            raise ValueError("unexpected or malformed double-brace token")
        yield left, match.group(1)
        end = match.end()
    tail = body[end:]
    if DELIMITER.search(tail):
        raise ValueError("unexpected or malformed double-brace token")
    yield tail, None


def validate(contract):
    if not isinstance(contract, dict) or contract.keys() != {
            "schema","id","version","body","variables"}:
        raise ValueError("contract requires schema, id, version, body, variables")
    if type(contract["schema"]) is not int or contract["schema"] != 1:
        raise ValueError("unsupported contract schema")
    if not ID.fullmatch(text(contract["id"],"id",64)):
        raise ValueError("invalid contract ID")
    if not VERSION.fullmatch(text(contract["version"],"version",20)):
        raise ValueError("version must be a plain major.minor.patch")
    body = text(contract["body"],"body",MAX_BODY)
    variables = contract["variables"]
    if not isinstance(variables,dict) or len(variables)>128:
        raise ValueError("variables must be an object with at most 128 declarations")
    for name, declaration in variables.items():
        if not NAME.fullmatch(text(name,"variable name",64)):
            raise ValueError("invalid variable name")
        if not isinstance(declaration,dict) or type(declaration.get("required")) is not bool:
            raise ValueError(f"{name}: required flag is mandatory and boolean")
        required = declaration["required"]
        if declaration.keys() != ({"required"} if required else {"required","default"}):
            raise ValueError(f"{name}: required slots forbid defaults; optional slots require one")
        if not required:
            text(declaration["default"],f"default for {name}",MAX_BODY)
    referenced = {v for _,v in slots(body) if v is not None}
    if referenced != variables.keys():
        raise ValueError("documented variables must equal referenced slots")
    return contract


def render(contract, supplied):
    validate(contract)
    if not isinstance(supplied,dict):
        raise ValueError("values must be an object")
    declarations = contract["variables"]
    if supplied.keys() - declarations.keys():
        raise ValueError("unexpected variables supplied")
    missing = [v for v,p in declarations.items() if p["required"] and v not in supplied]
    if missing:
        raise ValueError("missing required variables: "+", ".join(sorted(missing)))
    effective = {v: text(supplied[v],f"value for {v}",MAX_BODY)
                 if v in supplied else p["default"] for v,p in declarations.items()}
    pieces, length = [], 0
    for literal, var in slots(contract["body"]):
        replacement = "" if var is None else effective[var]
        length += len(literal) + len(replacement)
        if length > MAX_OUTPUT:
            raise ValueError("rendered text exceeds the output limit")
        pieces.extend((literal,replacement))
    return "".join(pieces)


def compare(old, new):
    validate(old)
    validate(new)
    if old["id"] != new["id"]:
        raise ValueError("contract IDs differ")
    if tuple(map(int,new["version"].split("."))) <= tuple(map(int,old["version"].split("."))):
        raise ValueError("new version must sort after old version")
    a,b = old["variables"],new["variables"]
    breaking, review, additive = [],[],[]
    for k in sorted(a.keys()-b.keys()):
        breaking.append({"kind":"removed_variable","name":k})
    for k in sorted(b.keys()-a.keys()):
        dest = breaking if b[k]["required"] else additive
        dest.append({"kind":"added_required" if b[k]["required"] else "added_optional","name":k})
    for k in sorted(a.keys()&b.keys()):
        if a[k]["required"] != b[k]["required"]:
            dest = breaking if b[k]["required"] else additive
            dest.append({"kind":"became_required" if b[k]["required"] else "became_optional","name":k})
        elif not a[k]["required"] and a[k]["default"] != b[k]["default"]:
            review.append({"kind":"changed_default","name":k})
    if old["body"] != new["body"]:
        review.append({"kind":"changed_body"})
    return {"id":old["id"], "from":old["version"], "to":new["version"],
            "from_sha256":digest(old),"to_sha256":digest(new),
            "input_compatible": not breaking, "breaking":breaking,
            "review":review,"additive":additive}


def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON key")
        obj[k]=v
    return obj


def bounded_int(token):
    if len(token)>12:
        raise ValueError("integer token exceeds size limit")
    return int(token)


def reject_numeric(token):
    raise ValueError("non-integer JSON numbers are not supported")


def read(path):
    with Path(path).open("rb") as fd:
        raw=fd.read(LIMIT+1)
    if len(raw)>LIMIT:
        raise ValueError("JSON input exceeds byte limit")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique,
                      parse_int=bounded_int, parse_float=reject_numeric, parse_constant=reject_numeric)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="command",required=True)
    v=sub.add_parser("validate");v.add_argument("contract")
    c=sub.add_parser("compare");c.add_argument("old");c.add_argument("new")
    c.add_argument("--fail-on-breaking",action="store_true")
    r=sub.add_parser("render");r.add_argument("contract");r.add_argument("values")
    r.add_argument("--expect-sha256")
    a=p.parse_args(argv)
    try:
        if a.command=="validate":
            contract=validate(read(a.contract))
            result={"id":contract["id"],"version":contract["version"],"sha256":digest(contract)}
        elif a.command=="compare":
            result=compare(read(a.old),read(a.new))
        else:
            contract=validate(read(a.contract))
            pin=a.expect_sha256
            if pin is not None and (not HASH.fullmatch(pin) or digest(contract)!=pin):
                raise ValueError("contract SHA-256 does not match expected digest")
            result={"id":contract["id"],"version":contract["version"],
                    "sha256":digest(contract),"rendered":render(contract,read(a.values))}
    except (OSError,ValueError,RecursionError) as err:
        p.exit(2,f"promptledger: {err}\n")
    print(json.dumps(result,indent=2,ensure_ascii=True))
    return 3 if a.command=="compare" and a.fail_on_breaking and not result["input_compatible"] else 0


if __name__=="__main__":
    sys.exit(main())
