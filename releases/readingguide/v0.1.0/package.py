"""Rebuild exact source-only product archive."""
import hashlib,sys,zipfile
from pathlib import Path
root=Path(__file__).resolve().parent
allowed={'README.md','PROVENANCE.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','guide.py','test_guide.py','examples/make_notes.py','examples/plan.json','package.py'}|{'native/'+n for n in ('shelfthread.py','notebook.py','test_notebook.py','test_shelfthread.py','LICENSE','LICENSE-LEGACY-MIT','LICENSE-SYNTHICSOFT-ATTRIBUTION','NOTICE','NOTICE-LEGACY','PROVENANCE.md')}
seen=set()
for row in (root/'SHA256SUMS').read_text().splitlines():
 h,n=row.split('  ',1);p=root/n
 if n not in allowed or n in seen or p.is_symlink() or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise SystemExit('invalid source '+n)
 seen.add(n)
if seen!=allowed:raise SystemExit('incomplete source')
with zipfile.ZipFile(sys.argv[1],'x') as z:
 for n in sorted(seen|{'SHA256SUMS'}):
  i=zipfile.ZipInfo(n,(2020,1,1,0,0,0));i.external_attr=0o100644<<16;i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,(root/n).read_bytes(),compresslevel=9)
