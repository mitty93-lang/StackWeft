"""Rebuild the reviewed edition from its exact manifest, never scan for input data."""
import hashlib
import pathlib
import re
import zipfile
import sys

APPROVED = frozenset({
    "CITATION.cff","LICENSE","LICENSE-SYNTHICSOFT-ATTRIBUTION","README.md",
    "StackWeft-LabelRelay-Annotation-Desk-v0.2.0.zip","TEST-RESULTS.txt","app.js",
    "examples/images.json","examples/text.json","index.html","package_release.py",
    "platform_app.py","style.css","test_platform.py",
})

def pack(root, destination):
    root=pathlib.Path(root).resolve()
    destination=pathlib.Path(destination)
    manifest=root/"SHA256SUMS"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValueError("Reviewed manifest required")
    sums=manifest.read_bytes()
    expected={}
    for line in sums.decode("ascii").splitlines():
        digest,name=line.split("  ",1)
        if name not in APPROVED or name in expected or not re.fullmatch("[0-9a-f]{64}",digest):
            raise ValueError("Manifest is not the approved source allowlist")
        expected[name]=digest
    if set(expected)!=APPROVED:
        raise ValueError("Manifest does not cover the exact approved source set")
    files={}
    for name,digest in expected.items():
        path=root/name
        if any(p.is_symlink() for p in [path,*path.parents] if p!=root and p.is_relative_to(root)):
            raise ValueError("Symlink is not approved source")
        if not path.is_file():
            raise ValueError("Missing approved source")
        b=path.read_bytes()
        if hashlib.sha256(b).hexdigest()!=digest:
            raise ValueError(f"Reviewed source digest changed: {name}")
        files[name]=b
    files["SHA256SUMS"]=sums
    # Exclusive creation. Neither existing artifact nor manifest is rewritten.
    with destination.open("xb") as handle, zipfile.ZipFile(handle,"w") as z:
        for n,b in sorted(files.items()):
            i=zipfile.ZipInfo(n,(1980,1,1,0,0,0))
            i.external_attr=0o100644<<16
            i.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(i,b)

if __name__=="__main__":
    pack(pathlib.Path(__file__).resolve().parent,sys.argv[1])
