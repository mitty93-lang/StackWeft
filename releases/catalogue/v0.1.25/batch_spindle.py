# SPDX-License-Identifier: MIT
# Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC
"""Build deterministic, padding-aware inference job batches from JSONL."""
import argparse
import json
from pathlib import Path
import re
import sys

ATTR = "Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC"
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,127}")
MAX_JOBS = 100000
MAX_LINE = 4096

def pos(n, field, low=1):
    if type(n) is not int or not low <= n <= 2**31-1:
        raise ValueError(f"{field} must be an integer between {low} and {2**31-1}")
    return n

def unique_fields(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON field")
        out[k] = v
    return out

def jobs(stream):
    found=set()
    for line in range(1,MAX_JOBS+2):
        data=stream.readline(MAX_LINE+1)
        if not data:
            return
        if len(data)>MAX_LINE or line>MAX_JOBS:
            raise ValueError("input exceeds JSONL line or job limit")
        row=json.loads(data, object_pairs_hook=unique_fields)
        if not isinstance(row,dict) or set(row)-{"id","model","input_tokens","output_limit"}:
            raise ValueError(f"invalid fields in line {line}")
        key, model=row.get("id"),row.get("model")
        if not all(isinstance(v,str) and ID.fullmatch(v) for v in (key,model)):
            raise ValueError(f"invalid job or model identifier in line {line}")
        if key in found:
            raise ValueError(f"duplicate job ID: {key}")
        found.add(key)
        yield (model, pos(row.get("input_tokens"),"input_tokens"), pos(row.get("output_limit"),"output_limit",0), key)

def plan(rows, tokens, items, window):
    """Optimize padding inside bounded input windows; use no server or model API."""
    tokens,items,window=[pos(n,"limit") for n in (tokens,items,window)]
    if window>MAX_JOBS: raise ValueError("window exceeds total job limit")
    rows=list(rows)
    if not rows: raise ValueError("input contains no jobs")
    if any(i+o>tokens for _,i,o,_ in rows): raise ValueError("a single job exceeds token budget")
    batches=[]
    def seal(model, batch, largest, budget):
        if batch:
            batches.append(dict(model=model, jobs=[k for _,_,_,k in batch],
                input_padded_tokens=largest*len(batch),
                output_reserved_tokens=budget, occupied_tokens=largest*len(batch)+budget))
    for off in range(0,len(rows),window):
        block=sorted(rows[off:off+window], key=lambda x:(x[0],-x[1],-x[2],x[3]))
        group=[];current=None;largest=budget=0
        for model,i,o,key in block:
            top=max(largest,i)
            if group and (current!=model or len(group)==items or top*(len(group)+1)+budget+o>tokens):
                seal(current,group,largest,budget)
                group=[];largest=budget=0
            current=model
            largest=max(largest,i)
            budget+=o
            group.append((model,i,o,key))
        seal(current,group,largest,budget)
    used=sum(x["occupied_tokens"] for x in batches)
    actual=sum(i+o for _,i,o,_ in rows)
    return dict(schema_version=1, job_count=len(rows), batch_count=len(batches), max_batch_tokens=tokens,
                max_batch_items=items, window_size=window, padding_tokens=used-actual,batches=batches)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("jsonl", type=Path); p.add_argument("--tokens", type=int, required=True)
    p.add_argument("--items", type=int, default=32); p.add_argument("--window",type=int,default=512)
    a=p.parse_args()
    try:
        if not a.jsonl.is_file(): raise ValueError("input must be a regular JSONL file")
        with a.jsonl.open("rb") as f: result=plan(jobs(f),a.tokens,a.items,a.window)
    except (OSError,ValueError) as e:
        p.exit(2,f"{ATTR}\nBatchSpindle: {str(e)!r}\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    main()
