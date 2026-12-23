"""Rebuild the exact ClimateIndex workbench ZIP from its checked manifest."""
import argparse,hashlib,re
from pathlib import Path, PurePosixPath
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
def build(destination):
    root=Path(__file__).resolve().parent
    manifest=(root/'SHA256SUMS').read_bytes()
    files={'SHA256SUMS':manifest}
    for line in manifest.decode('ascii').splitlines():
        digest,name=line.split('  ',1)
        if not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('invalid digest')
        p=PurePosixPath(name)
        if p.is_absolute() or '..' in p.parts or '\\' in name or str(p)!=name or name in files:raise ValueError('invalid member')
        candidate=root.joinpath(*p.parts)
        if candidate.is_symlink() or not candidate.is_file() or any((root.joinpath(*p.parts[:i])).is_symlink() for i in range(1,len(p.parts))):raise ValueError('invalid input')
        raw=candidate.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('manifest mismatch: '+name)
        files[name]=raw
    with ZipFile(destination,'x') as z:
        for name,raw in sorted(files.items()):
            i=ZipInfo(name,(2026,12,23,0,0,0));i.create_system=3;i.external_attr=0o100644<<16
            z.writestr(i,raw,compress_type=ZIP_DEFLATED,compresslevel=9)
    return hashlib.sha256(destination.read_bytes()).hexdigest()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args()
    try:print(build(a.destination))
    except (OSError,ValueError) as e:p.exit(2,str(e)+'\n')
