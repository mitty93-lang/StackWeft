"""Reproduce a StackWeft release ZIP from a checksummed source directory."""
import argparse
import hashlib
import os
import re
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo


def source_file(root, name):
    if not name or name.startswith("/") or "\\" in name or ":" in name or any(s in ("",".","..") for s in name.split("/")):
        raise ValueError(f"invalid release path: {name!r}")
    p = root
    for part in name.split("/"):
        p = p / part
        if p.is_symlink():
            raise ValueError(f"symlink is not permitted: {name}")
    if not p.resolve().is_relative_to(root) or not p.is_file():
        raise ValueError(f"missing release file: {name}")
    return p


def build(source, output):
    root = source.resolve()
    output = output.absolute()
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    if output.resolve().is_relative_to(root):
        raise ValueError("place output outside the source directory")
    entries = {"SHA256SUMS": source_file(root, "SHA256SUMS").read_bytes()}
    for line in entries["SHA256SUMS"].decode("utf-8").splitlines():
        digest, name = line.split(maxsplit=1)
        name = name.removeprefix("./")
        if not re.fullmatch(r"[a-f0-9]{64}", digest) or name in entries:
            raise ValueError("invalid or duplicate checksum entry")
        data = source_file(root, name).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError(f"source checksum mismatch: {name}")
        entries[name] = data
    if len(entries) == 1:
        raise ValueError("checksum manifest is empty")
    with tempfile.TemporaryDirectory(prefix=".stackweft-", dir=output.parent) as tmp:
        candidate = Path(tmp, "release.zip")
        marker = entries.get("PACKAGE-COMPRESSION", b"")
        if marker not in (b"", b"deflate\n"):
            raise ValueError("unknown package compression marker")
        with ZipFile(candidate, "x") as z:
            for name, content in sorted(entries.items()):
                info = ZipInfo(name, (2026, 12, 12, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                z.writestr(info, content, compress_type=ZIP_DEFLATED if marker else ZIP_STORED,
                           compresslevel=9 if marker else None)
        digest = hashlib.sha256(candidate.read_bytes()).hexdigest()
        os.link(candidate, output)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    try:
        print(build(a.source, a.output))
    except (OSError, ValueError) as exc:
        print(f"packaging failed: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
