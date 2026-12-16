"""Run a bounded pass through a local, version-pinned inference queue."""
import argparse
import sqlite3
import sys
from collections import deque
from pathlib import Path

import localbatch as batch


def run_pass(connection, jobs, rows, per_job):
    if not (1 <= jobs <= 20 and 1 <= rows <= 20_000 and 1 <= per_job <= 20_000):
        raise ValueError("invalid pass budget")
    snapshot = connection.execute(
        "SELECT id,name,version,row_count FROM job WHERE status='queued' ORDER BY rowid LIMIT 501"
    ).fetchall()
    if len(snapshot) > 500:
        raise ValueError("queue exceeds one-pass limit of 500 jobs")
    groups = {}
    for record in snapshot:
        groups.setdefault(record["name"], deque()).append(record)
    pending = deque(groups)
    held, processed, consumed = [], [], 0
    while pending:
        name = pending.popleft()
        record = groups[name].popleft()
        if groups[name]:
            pending.append(name)
        ident, count = record["id"], record["row_count"]
        if count > per_job:
            reason = "per-job-limit"
        elif len(processed) == jobs or consumed + count > rows:
            reason = "pass-budget"
        else:
            output = batch.run(connection, ident)
            receipt = output["receipt"]
            if (
                (receipt["job"], receipt["model"], receipt["version"], receipt["rows"])
                != (ident, name, record["version"], count)
                or batch.result(connection, ident) != output
            ):
                raise ValueError("committed receipt differs from queued job")
            processed.append(receipt)
            consumed += count
            continue
        held.append({"job": ident, "model": name, "rows": count, "reason": reason})
    return {"processed": processed, "held": held, "processed_rows": consumed}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path)
    parser.add_argument("--jobs", type=int, required=True)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--per-job", type=int, default=1000)
    args = parser.parse_args()
    connection = None
    try:
        connection = batch.open_db(args.workspace)
        sys.stdout.buffer.write(batch.enc(run_pass(connection, args.jobs, args.rows, args.per_job)))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        print(f"ServeBudget: {error}", file=sys.stderr)
        return 2
    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    raise SystemExit(main())
