# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data)!=dict or set(data)!={'lengths','limit','passes','align'}:raise ValueError()
    rows,limit,m,a=(data[k] for k in ('lengths','limit','passes','align'))
    if any(type(x)!=int or not 1<=x<=cap for x,cap in ((limit,512),(m,10000),(a,10**6))):raise ValueError()
    if type(rows)!=list or len(rows)>10000 or any(type(x)!=int or not 1<=x<=10**6 for x in rows):raise ValueError()
    if not rows:return dict(batches=[],peak=0)
    if len(rows)>limit*m:return dict(batches=[],peak=None)
    order=sorted(range(len(rows)),key=rows.__getitem__)
    costs=[((rows[i]+a-1)//a*a)**2 for i in order]
    def layout(cap):
        end=len(rows)
        batches=[]
        while end:
            k=min(limit,end,cap//costs[end-1])
            if not k or len(batches)==m:return None
            batches.append(order[end-k:end])
            end-=k
        return batches[::-1]
    lo,hi=costs[-1],costs[-1]*limit
    while lo<hi:
        mid=(lo+hi)//2
        if layout(mid) is None:lo=mid+1
        else:hi=mid
    return dict(batches=layout(lo),peak=lo)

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
