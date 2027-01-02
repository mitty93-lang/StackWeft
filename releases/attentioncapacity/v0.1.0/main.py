# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data)!=dict or set(data)!={'lengths','limit','align','launch','budget'}:raise ValueError()
    rows,limit,a,launch,budget=(data[k] for k in ('lengths','limit','align','launch','budget'))
    if any(type(x)!=int or not 0<=x<=cap for x,cap in ((limit,256),(a,10**6),(launch,10**18),(budget,10**18))):raise ValueError()
    if type(rows)!=list or len(rows)>256 or any(type(x)!=int or not 1<=x<=10**6 for x in rows):raise ValueError()
    if not limit or not a:raise ValueError()
    widths=[((x+a-1)//a*a)**2 for x in sorted(rows)]
    if not widths:return dict(peak=0,work=0)
    def minimum(peak):
        dp=[0]
        for i,w in enumerate(widths,1):
            dp.append(min((dp[i-j]+j*w+launch for j in range(1,min(limit,i,peak//w)+1)),default=budget+1))
        return dp[-1]
    lo,hi=widths[-1],limit*widths[-1]
    if minimum(hi)>budget:return dict(peak=None,work=None)
    while lo<hi:
        mid=(lo+hi)//2
        if minimum(mid)<=budget:hi=mid
        else:lo=mid+1
    return dict(peak=lo,work=minimum(lo))

def unique(pairs):
    if len(dict(pairs))!=len(pairs):
        raise ValueError
    return dict(pairs)

if __name__=='__main__':
    import json
    try:
        raw=sys.stdin.buffer.read(8388609)
        if len(raw)>8388608:
            raise ValueError
        print(json.dumps(solve(json.loads(raw.decode('utf8'),object_pairs_hook=unique))))
    except (ValueError,RecursionError):
        print('Invalid input. See README.md for allowed values.',file=sys.stderr)
        sys.exit(2)
