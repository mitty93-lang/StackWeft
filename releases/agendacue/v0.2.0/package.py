import hashlib,sys,zipfile,re
from pathlib import Path
root=Path(__file__).resolve().parent
manifest=(root/"SHA256SUMS").read_bytes();data={"SHA256SUMS":manifest}
for l in manifest.decode("ascii").splitlines():
 h,n=l.split("  ",1)
 if n in data or not re.fullmatch("[0-9a-f]{64}",h) or Path(n).is_absolute() or ".." in Path(n).parts:raise ValueError("manifest entry")
 p=root/n
 if any(x.is_symlink() for x in [p,*p.parents] if x.is_relative_to(root)):raise ValueError("symlink")
 b=p.read_bytes()
 if hashlib.sha256(b).hexdigest()!=h:raise ValueError("digest")
 data[n]=b
with zipfile.ZipFile(sys.argv[1],"x") as z:
 for n,b in sorted(data.items()):
  i=zipfile.ZipInfo(n,(1980,1,1,0,0,0));i.compress_type=zipfile.ZIP_DEFLATED;z.writestr(i,b)
print(hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
