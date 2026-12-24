"""Strict deterministic source-only package; no fixture, cache, outputs or model files."""
import argparse,hashlib,sys,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parent
ALLOW={"README.md","PROVENANCE.md","LICENSE-SYNTHICSOFT-ATTRIBUTION","PARENT-MIT-LICENSE","PARENT-MODEL-REUSE.md","PARENT-NOTICE","workbench.py","test_workbench.py","package.py","QUALIFICATION.json"}
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 a=argparse.ArgumentParser();a.add_argument("output",nargs="?");a.add_argument("--verify",action="store_true");a.add_argument("--manifest",action="store_true");x=a.parse_args()
 if x.manifest:
  assert set(p.name for p in ROOT.iterdir())<=ALLOW|{"SHA256SUMS"}
  (ROOT/"SHA256SUMS").write_text("".join(sha((ROOT/k).read_bytes())+"  "+k+"\n"for k in sorted(ALLOW)),encoding="ascii")
 expected=ALLOW|{"SHA256SUMS"}
 if set(p.name for p in ROOT.iterdir())!=expected:raise SystemExit("unexpected/missing source files")
 files={}
 for k in sorted(expected):
  p=ROOT/k
  if p.is_symlink() or not p.is_file():raise SystemExit("nonregular source")
  files[k]=p.read_bytes()
 if files["SHA256SUMS"]!="".join(sha(files[k])+"  "+k+"\n"for k in sorted(ALLOW)).encode():raise SystemExit("source digest mismatch")
 if x.output:
  with zipfile.ZipFile(x.output,"x")as z:
   for k,b in files.items():
    i=zipfile.ZipInfo(k,(2026,12,24,0,0,0));i.create_system=3;i.external_attr=0o100644<<16;z.writestr(i,b,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
  print(sha(Path(x.output).read_bytes()))
 else:print("Verified",len(ALLOW),"payloads, strict source only")
if __name__=="__main__":main()
