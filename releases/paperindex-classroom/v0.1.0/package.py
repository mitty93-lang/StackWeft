"""Build exact complete deterministic PaperIndex distribution."""
import hashlib,re,sys,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
NATIVE={'upstream':'939874e957ebefec006f9c938c5f800b2d7b6e3ae81c56e7e5ee6aec8d7fbdd6'}
OWN={'README.md','PROVENANCE.md','LICENSE-SYNTHICSOFT-ATTRIBUTION','studio.py','test_studio.py','examples/lesson.json','examples/decisions.json','package.py'}
def sha(b):return hashlib.sha256(b).hexdigest()
def regular(root,name):
 p=PurePosixPath(name)
 if not name or p.is_absolute() or '..' in p.parts or '\\' in name or str(p)!=name:raise ValueError('invalid manifest path')
 if any(root.joinpath(*p.parts[:i]).is_symlink() for i in range(1,len(p.parts)+1)):raise ValueError('symlink manifest member')
 f=root.joinpath(*p.parts)
 if not f.is_file():raise ValueError('missing regular manifest member')
 return f
def parse(data):
 out={}
 for row in data.decode('ascii').splitlines():
  h,name=row.split('  ',1)
  if not re.fullmatch('[0-9a-f]{64}',h) or name in out or name=='SHA256SUMS':raise ValueError('invalid or duplicate manifest member')
  out[name]=h
 return out
def expected():
 names=set(OWN)
 for name,pin in NATIVE.items():
  folder=name;manifest=folder+'/SHA256SUMS';b=regular(ROOT,manifest).read_bytes()
  if sha(b)!=pin:raise ValueError('native manifest mismatch')
  names.add(manifest)
  for n,h in parse(b).items():
   if Path(n).name!=n:raise ValueError('invalid native member')
   full=folder+'/'+n
   if full in names or sha(regular(ROOT,full).read_bytes())!=h:raise ValueError('native member mismatch')
   names.add(full)
 return names
def build(destination):
 m=regular(ROOT,'SHA256SUMS').read_bytes();entries=parse(m)
 if set(entries)!=expected():raise ValueError('incomplete or extra distribution inventory')
 files={'SHA256SUMS':m}
 for name,digest in entries.items():
  b=regular(ROOT,name).read_bytes()
  if sha(b)!=digest:raise ValueError('stale manifest hash')
  files[name]=b
 if sha(files['LICENSE-SYNTHICSOFT-ATTRIBUTION'])!='fb6091f117c5125fa93ed3e0587e6004db5436f581e15bcb5dfa4f28b4f0aa43':raise ValueError('canonical attribution mismatch')
 with zipfile.ZipFile(destination,'x') as z:
  for k,b in sorted(files.items()):
   i=zipfile.ZipInfo(k,(2020,1,1,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
 return sha(Path(destination).read_bytes())
if __name__=='__main__':
 try:
  if len(sys.argv)!=2:raise ValueError('usage: package.py destination.zip')
  print(build(sys.argv[1]))
 except (ValueError,OSError,UnicodeError) as e:raise SystemExit(str(e))
