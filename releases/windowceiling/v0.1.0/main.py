# SPDX-License-Identifier: MIT
import json,sys

def solve(data):
    rows, ceiling = data
    if type(rows) is not list or type(ceiling) is not int or ceiling < 0: raise ValueError()
    feasible=[]
    seen=set()
    for row in rows:
        if type(row) is not dict: raise ValueError()
        w,b,p=(row[key] for key in ("window_size","batch_count","padding_tokens"))
        if any(type(x) is not int for x in (w,b,p)) or w<1 or b<1 or p<0 or w in seen: raise ValueError()
        seen.add(w)
        if w<=ceiling: feasible.append((b,p,w))
    if not feasible: return {"selected":None}
    b,p,w=min(feasible)
    return {"selected":{"window_size":w,"batch_count":b,"padding_tokens":p}}

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError): sys.exit(2)
