import argparse,hashlib,zipfile
from pathlib import Path
R=Path(__file__).parent
N=['README.md','PROVENANCE.md','UPSTREAM-PROVENANCE.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','UPSTREAM-MIT','suitemill.py','studio.py','test_studio.py','package.py','fixtures/inputs.json','fixtures/suite.json','fixtures/plan.json','fixtures/baseline.json','fixtures/swap.json','fixtures/better.json','fixtures/drift.json']
def sums():return ''.join(hashlib.sha256((R/k).read_bytes()).hexdigest()+'  '+k+'\n' for k in sorted(N)).encode()
p=argparse.ArgumentParser();p.add_argument('output',nargs='?',type=Path);p.add_argument('--verify',action='store_true');p.add_argument('--manifest',action='store_true');a=p.parse_args()
if a.manifest:(R/'SHA256SUMS').write_bytes(sums())
if (R/'SHA256SUMS').read_bytes()!=sums():raise SystemExit('manifest mismatch')
actual={str(x.relative_to(R)) for x in R.rglob('*') if x.is_file()}
if actual!=set(N)|{'SHA256SUMS'} or any(x.is_symlink() for x in R.rglob('*')):raise SystemExit('unexpected package member')
if a.output:
    with a.output.open('xb') as f,zipfile.ZipFile(f,'w') as z:
        for k in sorted(N+['SHA256SUMS']):
            i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;i.external_attr=0o100644<<16;z.writestr(i,(R/k).read_bytes(),compresslevel=9)
print(len(N),'verified payloads')
