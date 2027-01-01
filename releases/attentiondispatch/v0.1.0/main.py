# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data)!=dict or set(data)!={'lengths','limit','align','peak','launch'}:raise ValueError()
    rows,limit,a,peak,launch=(data[k] for k in ('lengths','limit','align','peak','launch'))
    if any(type(x)!=int or not low<=x<=cap for x,low,cap in ((limit,1,256),(a,1,10**6),(peak,1,10**18),(launch,0,10**18))):raise ValueError()
    if type(rows)!=list or len(rows)>10000 or any(type(x)!=int or not 1<=x<=10**6 for x in rows):raise ValueError()
    order=sorted(range(len(rows)),key=rows.__getitem__)
    dp=[0]
    cuts=[0]
    for end,i in enumerate(order,1):
        cells=((rows[i]+a-1)//a*a)**2
        size=min(end,limit,peak//cells)
        if not size:return dict(cost=None,batches=[])
        cost,start=min((dp[j]+launch+(end-j)*cells,j) for j in range(end-size,end))
        cuts.append(start)
        dp.append(cost)
    batches=[]
    i=len(rows)
    while i:
        batches.append(order[cuts[i]:i])
        i=cuts[i]
    return dict(cost=dp[-1],batches=batches[::-1])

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
