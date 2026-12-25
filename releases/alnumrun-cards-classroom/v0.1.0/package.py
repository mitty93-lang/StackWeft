"""Deterministic exact distribution package."""
from pathlib import Path
import hashlib,sys,zipfile
R=Path(__file__).resolve().parent
NAMES=('CITATION.cff', 'EXAMPLE-PACKET.zip', 'EXAMPLE.json', 'LICENSE-SYNTHICSOFT-ATTRIBUTION', 'NOTICE', 'PROVENANCE.md', 'README.md', 'TEST-RESULTS.md', 'alnumruncards.py', 'package.py', 'test_alnumruncards.py', 'upstream/LICENSE', 'upstream/NOTICE', 'upstream/run-fragment.txt')
PINS={'EXAMPLE-PACKET.zip': 'f91cab51f31102c9e9319e41c79d60bd222dbab54ed257a6f5764840b4555c9f', 'LICENSE-SYNTHICSOFT-ATTRIBUTION': 'fb6091f117c5125fa93ed3e0587e6004db5436f581e15bcb5dfa4f28b4f0aa43', 'upstream/LICENSE': 'e9e9f0854e484bf75a145eabc32c338c54b764276585300014eba9bb39ed46be', 'upstream/NOTICE': 'dcacc5057659a51f41773d94be0a03ccb311d83c91867c7bc53e4fcf14f4b79b', 'upstream/run-fragment.txt': 'f4c44d64970fd64cb541fc6f818a9197970db9e9b43da7509684ff76e418ecec'}
def sha(b):return hashlib.sha256(b).hexdigest()
def build(dest):
    if dest.exists() or dest.is_symlink() or dest.suffix!=".zip":raise ValueError("fresh ZIP required")
    if len(NAMES)!=len(set(NAMES)) or len(NAMES)!=14 or not set(PINS)<=set(NAMES):raise ValueError("invalid fixed inventory")
    data={}
    for n in NAMES:
        p=R/n
        if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(R) or any(q.is_symlink() for q in p.parents if q.is_relative_to(R)):raise ValueError("missing or invalid input: "+n)
        b=p.read_bytes()
        if n in PINS and sha(b)!=PINS[n]:raise ValueError("fixed pin mismatch: "+n)
        data[n]=b
    manifest="".join(sha(data[n])+"  "+n+"\n" for n in sorted(data)).encode()
    m=R/"SHA256SUMS"
    if m.is_symlink() or not m.is_file() or not m.resolve().is_relative_to(R):raise ValueError("manifest must be a regular local file")
    if m.read_bytes()!=manifest:raise ValueError("manifest inventory/hash mismatch")
    data["SHA256SUMS"]=manifest
    with zipfile.ZipFile(dest,"x") as z:
        for k,v in sorted(data.items()):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,v,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
    print(sha(dest.read_bytes()))
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: package.py new.zip")
    build(Path(sys.argv[1]))
