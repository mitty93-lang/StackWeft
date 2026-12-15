# SPDX-License-Identifier: MIT
import json,sys
def solve(data):
    rows, batches, padding = data
    if type(rows) is not list or type(batches) is not int or type(padding) is not int or batches<1 or padding<0: raise ValueError()
    by_window={}
    for row in rows:
        w,b,p=(row[k] for k in ("window_size","batch_count","padding_tokens"))
        if any(type(x) is not int for x in (w,b,p)) or w<1 or b<1 or p<0 or w in by_window: raise ValueError()
        by_window[w]=(b,p)
    for w,(b,p) in sorted(by_window.items()):
        if b<=batches and p<=padding:
            return {"selected":{"window_size":w,"batch_count":b,"padding_tokens":p}}
    return {"selected":None}

if __name__=='__main__':
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft',file=sys.stderr)
    try:print(json.dumps(solve(json.load(sys.stdin))))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
