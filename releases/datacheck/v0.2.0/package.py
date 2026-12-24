"""Rebuild the exact private qualification candidate from clean source."""
import hashlib,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
manifest=root/'SHA256SUMS'
names=[]
for line in manifest.read_text().splitlines():
    h,n=line.split('  ',1);f=root/n
    if not f.resolve().is_relative_to(root) or hashlib.sha256(f.read_bytes()).hexdigest()!=h:raise SystemExit('manifest mismatch: '+n)
    names.append(n)
names.append('SHA256SUMS')
with zipfile.ZipFile(sys.argv[1],'x',compression=zipfile.ZIP_DEFLATED) as z:
    for n in sorted(names):
        i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,(root/n).read_bytes(),compresslevel=9)
