# SPDX-License-Identifier: MIT
"""Compare BatchSpindle reorder windows over supplied offline JSONL jobs."""
import argparse
import json
import sys
from pathlib import Path
from batch_spindle import ATTR, jobs, plan

def compare(rows, tokens, items, windows):
    if not windows or len(windows)>32 or len(windows)!=len(set(windows)):
        raise ValueError("Supply one to 32 unique windows.")
    rows=list(rows)
    results=[]
    for window in sorted(windows):
        result=plan(rows,tokens,items,window)
        results.append({k:result[k] for k in ("window_size","batch_count","padding_tokens")})
    keys=("window_size","batch_count","padding_tokens")
    frontier=[a for a in results if not any(
        all(b[k]<=a[k] for k in keys) and any(b[k]<a[k] for k in keys) for b in results)]
    return {"job_count":len(rows),"max_batch_tokens":tokens,"max_batch_items":items,
            "measurements":results,"pareto_frontier":frontier}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl",type=Path)
    p.add_argument("--tokens",type=int,required=True)
    p.add_argument("--items",type=int,default=32)
    p.add_argument("--windows",type=int,nargs="+",required=True)
    a=p.parse_args()
    print(ATTR,file=sys.stderr)
    try:
        with a.jsonl.open("rb") as stream:
            result=compare(jobs(stream),a.tokens,a.items,a.windows)
    except (ValueError,OSError) as exc:
        p.exit(2,f"WindowTally: {exc}\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
