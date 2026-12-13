"""EdgeWeight portable affine inference kit.
Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.
"""
import argparse
import base64
import binascii
import hashlib
import json
import math
from pathlib import Path
import sys

FLOAT = "stackweft.edgeweight.affine.v1"
PACKED = "stackweft.edgeweight.int8.v1"
ATTRIBUTION = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
MAX_BYTES = 16 * 1024 * 1024
MAX_CELL = 500_000
MAX_ROWS = 25_000
MAX_OPERATIONS = 20_000_000


def one_key(pairs):
    out = {}
    for key, val in pairs:
        if key in out:
            raise ValueError("duplicate JSON member: " + key)
        out[key] = val
    return out


def read(path):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("JSON byte limit exceeded")
    return json.loads(raw, object_pairs_hook=one_key)


def wire(document):
    return (json.dumps(document, allow_nan=False, sort_keys=True,
                       separators=(",", ":")) + "\n").encode("utf-8")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def scalar(value):
    require(type(value) in (int, float) and math.isfinite(value), "expected finite number")
    return float(value)


def vector(value, count):
    require(isinstance(value, list) and len(value) == count, "wrong vector length")
    return [scalar(x) for x in value]


def matrix(obj):
    require(isinstance(obj, dict) and obj.get("schema") == FLOAT, "invalid float schema")
    require(set(obj) == {"schema", "weights", "bias"}, "invalid float fields")
    w = obj["weights"]
    require(isinstance(w, list) and 1 <= len(w) <= MAX_CELL, "invalid output count")
    require(isinstance(w[0], list) and 1 <= len(w[0]) <= MAX_CELL, "empty weight row")
    ni = len(w[0])
    require(ni * len(w) <= MAX_CELL, "too many weights")
    return [vector(r, ni) for r in w], vector(obj["bias"], len(w)), ni


def digest(obj):
    return hashlib.sha256(wire(obj)).hexdigest()


def quantize(obj):
    w, b, ni = matrix(obj)
    code = bytearray()
    scales = []
    for row in w:
        peak = max(map(abs, row))
        scale = peak / 127
        if not scale:
            scale = peak if peak else 1.0
        scales.append(scale)
        code.extend((max(-127, min(127, round(x / scale))) & 255) for x in row)
    canonical = {"schema": FLOAT, "weights": w, "bias": b}
    body = dict(schema=PACKED, attribution=ATTRIBUTION, input_count=ni, output_count=len(w),
                bias=b, scales=scales, data=base64.b64encode(code).decode("ascii"),
                float_sha256=digest(canonical))
    return dict(body, content_sha256=digest(body))


def unwrap(obj):
    fields = {"schema", "attribution", "input_count", "output_count", "bias",
              "scales", "data", "float_sha256", "content_sha256"}
    require(isinstance(obj, dict) and set(obj) == fields and obj["schema"] == PACKED, "invalid int8 schema")
    require(obj["attribution"] == ATTRIBUTION, "wrong attribution")
    ni, no = (obj[k] for k in ("input_count", "output_count"))
    require(type(ni) is int and type(no) is int and ni > 0 and no > 0 and ni * no <= MAX_CELL,
            "invalid dimensions")
    for field in ("float_sha256", "content_sha256"):
        s = obj[field]
        require(isinstance(s, str) and len(s) == 64 and all(c in "0123456789abcdef" for c in s),
                "invalid SHA-256 field")
    require(obj["content_sha256"] == digest({k:v for k,v in obj.items() if k != "content_sha256"}),
            "packed SHA-256 mismatch")
    scales = vector(obj["scales"], no)
    require(min(scales) > 0, "nonpositive scale")
    b = vector(obj["bias"], no)
    payload = obj["data"]
    require(isinstance(payload, str) and len(payload) == ((ni * no + 2) // 3) * 4, "incorrect payload size")
    try:
        raw = base64.b64decode(payload, validate=True)
    except binascii.Error as exc:
        raise ValueError("invalid base64 payload") from exc
    require(base64.b64encode(raw).decode("ascii") == payload and len(raw) == ni * no and 128 not in raw,
            "invalid int8 codes")
    return memoryview(raw).cast("b"), scales, b, ni


def predict_float(rows, b, x):
    return [scalar(bias + math.fsum(a * v for a,v in zip(row, x))) for row,bias in zip(rows,b)]


def predict_packed(data, scales, b, ni, x):
    return [scalar(bias + math.fsum((code * scale) * v for code,v in
             zip(data[i*ni:(i+1)*ni], x))) for i,(scale,bias) in enumerate(zip(scales,b))]


def argmax(numbers):
    return max(range(len(numbers)), key=numbers.__getitem__)


def sample_vectors(obj, ni, no):
    require(isinstance(obj, list) and 1 <= len(obj) <= MAX_ROWS, "sample count outside limits")
    require(len(obj) * ni * no <= MAX_OPERATIONS, "sample work limit exceeded")
    return (vector(x, ni) for x in obj)


def eval_pair(model, packed, samples, max_error, min_agreement, max_ratio):
    w,b,ni = matrix(model)
    data,scales,pb,pni = unwrap(packed)
    expected = digest({"schema": FLOAT, "weights": w, "bias": b})
    require(ni == pni and len(b) == len(pb) and expected == packed["float_sha256"],
            "quantized package does not refer to this float model")
    maximum = total = 0.0
    hits = 0
    for x in sample_vectors(samples, ni, len(b)):
        f, q = predict_float(w,b,x), predict_packed(data,scales,pb,ni,x)
        errors = [scalar(abs(a-c)) for a,c in zip(f,q)]
        maximum = max(maximum, *errors)
        total = scalar(total + math.fsum(errors))
        hits += int(argmax(f) == argmax(q))
    n = len(samples)
    ratio = len(wire(packed)) / len(wire({"schema": FLOAT, "weights": w,"bias": b}))
    score = hits/n
    checks = dict(max_absolute_error=maximum <= max_error, argmax_agreement=score >= min_agreement,
                  canonical_json_size_ratio=ratio <= max_ratio)
    return dict(schema="stackweft.edgeweight.qualification.v1", attribution=ATTRIBUTION, samples=n,
                outputs=len(b), agreement_count=hits, agreement=score, max_absolute_error=maximum,
                mean_absolute_error=total/(n*len(b)), canonical_json_size_ratio=ratio,
                weight_codes_bytes=len(data), equivalent_float64_weight_bytes=8*len(data),
                checks=checks, passed=all(checks.values()))


def main(argv=None):
    parser=argparse.ArgumentParser(description="Compress affine coefficients and qualify error on recorded local inputs.")
    sub=parser.add_subparsers(dest="cmd",required=True)
    pack=sub.add_parser("pack"); pack.add_argument("model")
    run=sub.add_parser("predict"); run.add_argument("packed"); run.add_argument("samples")
    ev=sub.add_parser("qualify")
    for arg in ("model","packed","samples"): ev.add_argument(arg)
    ev.add_argument("--max-error",required=True,type=float)
    ev.add_argument("--min-agreement",required=True,type=float)
    ev.add_argument("--max-ratio",required=True,type=float)
    args=parser.parse_args(argv)
    try:
        if args.cmd=="pack":
            result=quantize(read(args.model))
        elif args.cmd=="predict":
            data, scales, b, ni=unwrap(read(args.packed))
            result=[predict_packed(data,scales,b,ni,x) for x in sample_vectors(read(args.samples),ni,len(b))]
        else:
            require(scalar(args.max_error)>=0 and 0<=scalar(args.min_agreement)<=1 and scalar(args.max_ratio)>0,
                    "budget out of range")
            result=eval_pair(read(args.model),read(args.packed),read(args.samples),
                             args.max_error,args.min_agreement,args.max_ratio)
        sys.stdout.write(wire(result).decode("ascii"))
        return 2 if args.cmd == "qualify" and not result["passed"] else 0
    except (OSError, ValueError, OverflowError, RecursionError) as e:
        print(f"edge_weight: {e}",file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
