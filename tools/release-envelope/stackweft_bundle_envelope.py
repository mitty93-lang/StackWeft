"""StackWeft's fixed v0.1.29 bundle envelope; use beside stackweft_public_bundle.py."""
import argparse
import json
from pathlib import Path
import re
import sys
import stackweft_public_bundle as packaging

REQUEST="stackweft.bundle-request.v1"
PENDING="stackweft.bundle-pending-receipt.v1"
ACK="stackweft.bundle-acknowledgment.v1"
DONE="stackweft.bundle-acknowledged-receipt.v1"
OP="assemble_public_release_bundle"
RID=re.compile(r"[a-z][a-z0-9-]{7,63}")
MANIFEST_ROWS=(17,14)
INPUT_BYTES=(65099,9246)
BUNDLE_BYTES=75784
BUNDLE_SHA256="a2d00fe4205a900d902ec9a687cc14af8c405c6f455ddb64fa02d5adfd392702"
JSON_LIMIT=8192

def require(condition,message):
    if not condition: raise ValueError(message)

def object_pairs(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,"duplicate JSON field")
        out[k]=v
    return out

def local_bytes(path,limit):
    with Path(path).open("rb") as f:
        raw=f.read(limit+1)
    require(len(raw)<=limit,"input size exceeds limit")
    return raw

def json_file(path):
    return json.loads(local_bytes(path,JSON_LIMIT),object_pairs_hook=object_pairs)

def strict(obj, expected):
    require(isinstance(obj,dict) and set(obj)==set(expected),"unexpected or missing envelope fields")

def wire(obj):
    return (json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()

def digest(obj):
    return packaging.h(wire(obj))

def request(path):
    obj=json_file(path)
    strict(obj,("schema","operation","release_version","request_id"))
    require(obj["schema"]==REQUEST and obj["operation"]==OP and obj["release_version"]==packaging.RELEASE,
            "unrecognized StackWeft bundle operation or release")
    require(isinstance(obj["request_id"],str) and RID.fullmatch(obj["request_id"]),"invalid request identifier")
    return obj

def expected_inputs():
    return [dict(name=n,sha256=sha,bytes=b,verified_members=m)
            for (n,sha),b,m in zip(packaging.EXPECTED,INPUT_BYTES,MANIFEST_ROWS)]

def pending(req):
    # Domain-separated digest of this pending receipt, excluding the digest field itself.
    body=dict(schema=PENDING,operation=OP,project="StackWeft",release_version=packaging.RELEASE,
        request_id=req["request_id"],request_sha256=digest(req),status="pending_acknowledgment",
        bundle=dict(sha256=BUNDLE_SHA256,bytes=BUNDLE_BYTES),inputs=expected_inputs(),attribution=packaging.A)
    return dict(body,pending_receipt_sha256=digest(body))

def validate_artifact(data):
    require(len(data)==BUNDLE_BYTES and packaging.h(data)==BUNDLE_SHA256,"bundle bytes differ from pinned release")

def assemble(req, catalogue, model):
    bundle, inner=packaging.assemble(catalogue,model)
    receipt=pending(req)
    validate_artifact(bundle)
    require(inner["inputs"]==receipt["inputs"],"release input receipts differ from pinned evidence")
    return bundle,receipt

def acknowledge(req, receipt_path, ack_path, bundle_path):
    want=pending(req)
    got=json_file(receipt_path)
    require(wire(got)==wire(want),"pending receipt does not match exact request and bundle")
    a=json_file(ack_path)
    correct={k:want[k] for k in ("request_id","request_sha256","pending_receipt_sha256")}
    require(wire(a)==wire(dict(correct,schema=ACK)),"acknowledgment does not match pending receipt")
    validate_artifact(local_bytes(bundle_path,BUNDLE_BYTES))
    obj=dict(correct,schema=DONE,release_version=packaging.RELEASE,status="acknowledged_locally",
             bundle=want["bundle"],attribution=packaging.A)
    return dict(obj,acknowledged_receipt_sha256=digest(obj))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    c=p.add_subparsers(dest="action",required=True)
    a=c.add_parser("assemble")
    for n in ("request","catalogue","model"): a.add_argument(n)
    a.add_argument("--emit-bundle",action="store_true",
        help="send ZIP to stdout and pending receipt to stderr; otherwise emit pending receipt only")
    a=c.add_parser("acknowledge")
    for n in ("request","pending_receipt","acknowledgment","bundle"): a.add_argument(n)
    args=p.parse_args()
    try:
        req=request(args.request)
        if args.action=="assemble":
            bundle,receipt=assemble(req,args.catalogue,args.model)
            if args.emit_bundle:
                sys.stdout.buffer.write(bundle)
                sys.stderr.buffer.write(wire(receipt))
            else: sys.stdout.buffer.write(wire(receipt))
        else:
            sys.stdout.buffer.write(wire(acknowledge(req,args.pending_receipt,args.acknowledgment,args.bundle)))
        return 0
    except (OSError,ValueError,KeyError,RecursionError,packaging.BadZipFile) as exc:
        print(f"stackweft-envelope: {exc}",file=sys.stderr)
        return 1

if __name__=="__main__":
    sys.exit(main())
