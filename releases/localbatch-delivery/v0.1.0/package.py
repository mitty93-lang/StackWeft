import hashlib,sys,zipfile
from pathlib import Path,PurePosixPath
root=Path(__file__).resolve().parent;files={'SHA256SUMS':(root/'SHA256SUMS').read_bytes()}
for line in files['SHA256SUMS'].decode('ascii').splitlines():
 h,name=line.split('  ',1);p=PurePosixPath(name)
 if p.is_absolute() or '..' in p.parts or name in files or '\\' in name or str(p)!=name:raise SystemExit('invalid manifest path')
 path=root.joinpath(*p.parts)
 if any(root.joinpath(*p.parts[:i]).is_symlink() for i in range(1,len(p.parts)+1)) or not path.is_file():raise SystemExit('invalid file')
 b=path.read_bytes()
 if hashlib.sha256(b).hexdigest()!=h:raise SystemExit('invalid hash')
 files[name]=b
with zipfile.ZipFile(sys.argv[1],'x') as z:
 for name,b in sorted(files.items()):
  i=zipfile.ZipInfo(name,(2026,12,23,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
