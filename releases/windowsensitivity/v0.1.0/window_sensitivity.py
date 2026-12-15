# SPDX-License-Identifier: MIT
"""Calculate breakpoints for the best measured plan as its reorder ceiling grows."""
def solve(rows):
    if type(rows) is not list: raise ValueError()
    plans={}
    for row in rows:
        window,batches,padding=(row[k] for k in ("window_size","batch_count","padding_tokens"))
        if any(type(x) is not int for x in (window,batches,padding)) or window<1 or batches<1 or padding<0 or window in plans:
            raise ValueError()
        plans[window]=(batches,padding)
    result=[]
    best=None
    for window,(batches,padding) in sorted(plans.items()):
        score=(batches,padding,window)
        if best is None or score<best:
            best=score
            result.append({"from_ceiling":window,"batch_count":batches,"padding_tokens":padding})
    return result

if __name__=='__main__':
    import json,sys
    print('Adam Joseph Rivers, CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/StackWeft',file=sys.stderr)
    try: print(json.dumps(solve(json.load(sys.stdin)),allow_nan=False))
    except (ValueError,TypeError,KeyError,OverflowError):sys.exit(2)
