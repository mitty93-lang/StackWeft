"""Rebuild exact approved source only, not local databases or exports."""
import hashlib,re,sys,zipfile
from pathlib import Path
APPROVED=frozenset({'legacy/example-report.json', 'legacy/test_foldfence.py', 'legacy/NOTICE', 'LICENSE-SYNTHICSOFT-ATTRIBUTION', 'test_studio.py', 'README.md', 'legacy/qualification-results.json', 'legacy/README.md', 'legacy/DATA-PROVENANCE.md', 'package_release.py', 'legacy/qualify_wine.py', 'legacy/fixtures/wine-excerpt.csv', 'studio.py', 'legacy/TEST-RESULTS.txt', 'legacy/foldfence.py', 'legacy/LICENSE', 'legacy/SHA256SUMS', 'legacy/example-clean.csv'})
root=Path(__file__).resolve().parent
manifest=(root/"SHA256SUMS").read_bytes(); files={"SHA256SUMS":manifest}
for line in manifest.decode("ascii").splitlines():
    digest,name=line.split("  ",1)
    if name not in APPROVED or name in files or not re.fullmatch(r"[0-9a-f]{64}",digest):raise ValueError("invalid manifest")
    path=root/name
    if any(x.is_symlink() for x in (path,*path.parents) if x!=root and x.is_relative_to(root)) or not path.is_file():raise ValueError("missing regular source")
    b=path.read_bytes()
    if hashlib.sha256(b).hexdigest()!=digest:raise ValueError("source digest mismatch")
    files[name]=b
if set(files)-{"SHA256SUMS"}!=APPROVED:raise ValueError("incomplete source manifest")
with zipfile.ZipFile(sys.argv[1],"x") as z:
    for n,b in sorted(files.items()):
        i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
