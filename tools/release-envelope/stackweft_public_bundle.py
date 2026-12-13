"""Offline, fixed-input StackWeft v0.1.29 public release bundler."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile, ZipInfo, ZIP_STORED, BadZipFile
RELEASE="0.1.29"
A="Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
EXPECTED=(
 ("StackWeft-catalogue-v0.1.29.zip","464e263696c801f4829696f46a3f0a7b7492edfc939448beb137f8f4c2b6a74e"),
 ("StackWeft-cyclemark-v0.1.0.zip","5a0d0c1d90b632b0e3e509075b56dbe67a9783c9d690d479d9c7a40acb17e2ea"),
)
def h(b): return hashlib.sha256(b).hexdigest()
def wire(v): return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def verify_source(path, expected):
    name,digest=expected
    with Path(path).open("rb") as stream: blob=stream.read(1024*1024+1)
    if len(blob)>1024*1024 or h(blob)!=digest: raise ValueError("wrong release bytes: "+name)
    with ZipFile(io.BytesIO(blob)) as z:
        records=z.read("SHA256SUMS").decode().splitlines()
        members={}
        for row in records:
            cod,p=row.split("  ",1)
            p=p.removeprefix("./")
            if p in members or h(z.read(p))!=cod: raise ValueError("source member mismatch")
            members[p]=cod
        m=z.namelist()
        if len(m)!=len(members)+1 or set(m)!=set(members)|{"SHA256SUMS"}:
            raise ValueError("ZIP members do not match listed checksums")
    return name,blob,dict(name=name,bytes=len(blob),sha256=digest,verified_members=len(members))
def assemble(catalogue, model):
    received=[verify_source(p,x) for p,x in zip((catalogue,model),EXPECTED)]
    evidence=[r[2] for r in received]
    data={name:blob for name,blob,_ in received}
    data["release-manifest.json"]=wire(dict(schema="stackweft.local-bundle-manifest.v1",release_version=RELEASE,
       attribution=A,canonical_release_commit="535428d77d2f3cb06a15d8b59db5f09053ed4eb8",inputs=evidence))
    data["SHA256SUMS"]="".join(f"{h(b)}  {name}\n" for name,b in sorted(data.items())).encode()
    result=io.BytesIO()
    with ZipFile(result,"w") as zipfile:
        for name,b in sorted(data.items()):
            i=ZipInfo(name,(2026,12,13,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            zipfile.writestr(i,b,compress_type=ZIP_STORED)
    bundle=result.getvalue()
    receipt=dict(schema="stackweft.local-bundle-receipt.v1",project="StackWeft",release_version=RELEASE,
        status="assembled_locally",bytes=len(bundle),sha256=h(bundle),inputs=evidence,attribution=A)
    return bundle,receipt
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("catalogue");p.add_argument("model")
    p.add_argument("--emit-bundle",action="store_true",
                   help="write ZIP to stdout and JSON receipt to stderr; default only verifies and emits the JSON receipt")
    a=p.parse_args()
    try:
        b,r=assemble(a.catalogue,a.model)
    except (OSError,ValueError,KeyError,BadZipFile) as e:
        print(f"stackweft-public-bundle: {e}",file=sys.stderr);return 1
    if a.emit_bundle:
        sys.stdout.buffer.write(b);sys.stderr.buffer.write(wire(r))
    else: sys.stdout.buffer.write(wire(r))
    return 0
if __name__=="__main__": sys.exit(main())
