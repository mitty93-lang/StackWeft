"""Back up or restore a pinned LocalBatch workspace without replacing files."""
import argparse
import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

import localbatch as b

MAX = 30_000_000


def verify(c):
    c.execute("PRAGMA trusted_schema=OFF")
    c.execute("PRAGMA foreign_keys=ON")
    if c.execute("PRAGMA user_version").fetchone()[0] != 1:
        raise ValueError("unsupported workspace version")
    expected = {sql.split()[2]: sql for sql in b.DDL}
    found = list(c.execute("SELECT type,name,sql FROM sqlite_schema WHERE name NOT LIKE 'sqlite_%'"))
    if any(r["type"] != "table" for r in found) or {r["name"]: r["sql"] for r in found} != expected:
        raise ValueError("workspace schema differs from the fixed native schema")
    if [r[0] for r in c.execute("PRAGMA integrity_check(1)")] != ["ok"] or c.execute("PRAGMA foreign_key_check").fetchone():
        raise ValueError("SQLite integrity check failed")
    models, jobs, complete, rows = {}, 0, 0, 0
    for r in c.execute("SELECT * FROM model"):
        if len(models) >= 100:
            raise ValueError("workspace model limit exceeded")
        n, v = b.nz(r["name"]), b.nz(r["version"])
        manifest, adapter = b.stored(dict(r) | {"revoked": 0})
        models[n, v] = manifest, adapter, r["pin"], r["revoked"]
    for r in c.execute("SELECT * FROM active"):
        if models[r["name"], r["version"]][3]:
            raise ValueError("active model is revoked")
    for r in c.execute("SELECT * FROM job"):
        jobs += 1
        manifest, adapter, pin, revoked = models[r["name"], r["version"]]
        ident, count = b.nz(r["id"]), r["row_count"]
        b.pin(r["fingerprint"])
        if jobs > 1000 or type(count) is not int or not 1 <= count <= b.MAX_ROWS:
            raise ValueError("job or row limit exceeded")
        if r["status"] == "queued":
            raw = bytes(r["body"])
            if revoked or b.digest(raw) != r["fingerprint"] or len(adapter.inputs(b.decode(raw))) != count:
                raise ValueError("queued input no longer matches its pinned job")
        else:
            receipt = b.result(c, ident)["receipt"]
            if (receipt["model_manifest_sha256"], receipt["data_source_sha256"], receipt["rows"], receipt["adapter"], receipt["status"]) != (
                pin, manifest["provenance_sha256"], count, manifest["adapter"], "complete"
            ):
                raise ValueError("completed result no longer matches its pinned job")
            complete += 1
        rows += count
    return {"models": len(models), "jobs": jobs, "completed": complete, "rows": rows}


def atomic_new(path, raw):
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".serverecovery-", delete=False) as file:
            temp = Path(file.name)
            file.write(raw)
            file.flush()
            os.fsync(file.fileno())
        os.link(temp, path)
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def transfer(mode, src, dest, pin):
    if src.is_symlink() or not src.is_file() or src.stat().st_size > MAX:
        raise ValueError("source must be a bounded regular file")
    if dest.is_symlink() or dest.exists():
        raise ValueError("destination already exists")
    store = sqlite3.connect(":memory:", isolation_level=None)
    store.row_factory = sqlite3.Row
    try:
        if mode == "backup":
            if pin is not None:
                raise ValueError("external pin is required only for restore")
            c = sqlite3.connect(src.resolve().as_uri() + "?mode=ro", uri=True, timeout=3)
            try:
                c.execute("PRAGMA trusted_schema=OFF")
                c.execute("PRAGMA query_only=ON")
                if c.execute("PRAGMA journal_mode").fetchone()[0] == "wal":
                    raise ValueError("WAL-mode source is not supported; preserve the database and its WAL")
                deadline = time.monotonic() + 8

                def bounded_progress(status, remaining, total):
                    if time.monotonic() > deadline or total * page_size > MAX:
                        raise ValueError("snapshot exceeded time or size budget")

                page_size = c.execute("PRAGMA page_size").fetchone()[0]
                c.backup(store, pages=64, sleep=0.05, progress=bounded_progress)
            finally:
                c.close()
            proof = verify(store)
            raw = store.serialize()
        else:
            raw = b.bounded(src, MAX)
            if b.digest(raw) != b.pin(pin):
                raise ValueError("snapshot does not match the trusted SHA-256")
            if raw[:16] != b"SQLite format 3\x00" or raw[18:20] != b"\x01\x01":
                raise ValueError("unsupported snapshot file format")
            store.deserialize(raw)
            proof = verify(store)
        if len(raw) > MAX:
            raise ValueError("snapshot exceeds size budget")
        atomic_new(dest, raw)
        return proof | {"sha256": b.digest(raw), "bytes": len(raw)}
    finally:
        store.close()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("operation", choices=["backup", "restore"])
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--sha256")
    a = p.parse_args()
    try:
        sys.stdout.buffer.write(b.enc(transfer(a.operation, a.source, a.output, a.sha256)))
        return 0
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error) as e:
        print(f"ServeRecovery: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
