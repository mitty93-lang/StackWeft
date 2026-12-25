"""Deterministic exact distribution package."""
from pathlib import Path
import hashlib,sys,zipfile
R=Path(__file__).resolve().parent
NAMES=('CITATION.cff', 'EXAMPLE-PACKET.zip', 'EXAMPLE.json', 'LICENSE', 'LICENSE-SYNTHICSOFT-ATTRIBUTION', 'NOTICE', 'PROVENANCE.md', 'README.md', 'TEST-RESULTS.md', 'classroom_branches.py', 'logiccards.py', 'package.py', 'test_logiccards.py', 'upstream/LICENSE', 'upstream/NOTICE')
PINS={'EXAMPLE-PACKET.zip': '310109507596426e351447eba80ef724f62ebb34bea5202eb45120f9d85183e5', 'LICENSE': 'e9e9f0854e484bf75a145eabc32c338c54b764276585300014eba9bb39ed46be', 'LICENSE-SYNTHICSOFT-ATTRIBUTION': 'fb6091f117c5125fa93ed3e0587e6004db5436f581e15bcb5dfa4f28b4f0aa43', 'NOTICE': 'b33331d95492ec5e2e3f4fbc8cdaeb283e492a2f37d282023f9f7141795e0bcd', 'classroom_branches.py': '5c70dbe25e2ce1a5302733c9babe28d3b75086081f61339fc4d9952a3d45bb0e', 'upstream/LICENSE': 'e9e9f0854e484bf75a145eabc32c338c54b764276585300014eba9bb39ed46be', 'upstream/NOTICE': 'b33331d95492ec5e2e3f4fbc8cdaeb283e492a2f37d282023f9f7141795e0bcd'}
def sha(b):return hashlib.sha256(b).hexdigest()
def build(dest):
    if dest.exists() or dest.is_symlink() or dest.suffix!=".zip":raise ValueError("fresh ZIP required")
    if len(NAMES)!=len(set(NAMES)) or len(NAMES)!=15 or not set(PINS)<=set(NAMES):raise ValueError("invalid fixed inventory")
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
