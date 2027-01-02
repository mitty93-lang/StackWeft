# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def options(data):
    if type(data)!=dict or set(data)!={'lengths','limit','align','peak'}:raise ValueError()
    rows,limit,a,peak=(data[k] for k in ('lengths','limit','align','peak'))
    if any(type(x)!=int or not 1<=x<=cap for x,cap in ((limit,256),(a,10**6),(peak,10**18))):raise ValueError()
    if type(rows)!=list or len(rows)>256 or any(type(x)!=int or not 1<=x<=10**6 for x in rows):raise ValueError()
    widths=[((x+a-1)//a*a)**2 for x in sorted(rows)]
    n=len(rows)
    if not n:return dict(frontier=[[0,0]])
    if peak<widths[-1]:return dict(frontier=[])
    prev=[0]+[None]*n
    frontier=[]
    for count in range(1,n+1):
        cur=[None]*(n+1)
        for end in range(count,min(count*limit,n)+1):
            cost=widths[end-1]
            start=max(count-1,end-limit,end-peak//cost)
            cur[end]=min((prev[j]+(end-j)*cost for j in range(start,end) if prev[j] is not None),default=None)
        if cur[n] is not None and (not frontier or cur[n]<frontier[-1][1]):
            frontier.append([count,cur[n]])
            if cur[n]==sum(widths):break
        prev=cur
    return dict(frontier=frontier)

def solve(data):
    from fractions import Fraction
    if type(data)!=dict or 'budget' not in data:raise ValueError()
    b=data['budget']
    if type(b)!=int or not 0<=b<=10**18:raise ValueError()
    points=options({k:v for k,v in data.items() if k!='budget'})['frontier']
    if points==[[0,0]]:return dict(overhead='unbounded',plans=points)
    valid=[(Fraction(b-c,k),[k,c]) for k,c in points if c<=b]
    if not valid:return dict(overhead=None,plans=[])
    best=max(v for v,p in valid)
    return dict(overhead=str(best),plans=[p for v,p in valid if v==best])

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
