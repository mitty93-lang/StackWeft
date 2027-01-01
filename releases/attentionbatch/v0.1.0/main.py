# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data)!=dict or set(data)!={'lengths','limit','cells','align'}:
        raise ValueError
    rows,limit,cells=data['lengths'],data['limit'],data['cells']
    if (type(limit)!=int or not 1<=limit<=512 or type(cells)!=int or not 1<=cells<=10**12
        or type(rows)!=list or len(rows)>10000 or any(type(x)!=int or not 1<=x<=cells for x in rows)):
        raise ValueError
    a=data['align']
    if type(a)!=int or not 1<=a<=cells or any(((x+a-1)//a*a)**2>cells for x in rows):raise ValueError
    ways=[1]
    order=sorted(range(len(rows)),key=rows.__getitem__)
    dp=[(0,0)]
    prev=[]
    for i,item in enumerate(order,1):
        width=(rows[item]+a-1)//a*a
        size=min(i,limit,cells//(width**2))
        choices=[(dp[j][0]+1,dp[j][1]+width**2*(i-j)) for j in range(i-size,i)]
        best=min(choices)
        dp.append(best)
        ways.append(sum(ways[i-size+j] for j,c in enumerate(choices) if c==best))
        prev.append(i-size+choices.index(best))
    batches=[]
    i=len(rows)
    while i:
        j=prev[i-1]
        batches.append(order[j:i])
        i=j
    return dict(batches=batches[::-1],sorted_ways=ways[-1],excess=dp[-1][1]-sum(x*x for x in rows))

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
