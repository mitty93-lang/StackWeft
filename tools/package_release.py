"""Reproduce a StackWeft release ZIP from its checksummed source directory."""
import argparse,hashlib
from pathlib import Path
from zipfile import ZipFile,ZipInfo

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    root=a.source.resolve()
    entries={"SHA256SUMS":(root/"SHA256SUMS").read_bytes()}
    for line in entries["SHA256SUMS"].decode().splitlines():
        digest, name=line.split(maxsplit=1)
        name=name.removeprefix("./")
        target=(root/name).resolve()
        if not target.is_relative_to(root) or name in entries:
            raise ValueError("invalid release path")
        content=target.read_bytes()
        if hashlib.sha256(content).hexdigest()!=digest:
            raise ValueError("checksum mismatch")
        entries[name]=content
    with ZipFile(a.output,"x") as z:
        for name,content in sorted(entries.items()):
            info=ZipInfo(name,(2026,12,12,0,0,0))
            info.create_system=3
            info.external_attr=0o100644<<16
            z.writestr(info,content)
    print(hashlib.sha256(a.output.read_bytes()).hexdigest())
