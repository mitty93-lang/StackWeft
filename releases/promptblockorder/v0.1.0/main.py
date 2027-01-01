# SPDX-License-Identifier: LicenseRef-NULLIFY-Attribution-1.0
if __name__ == '__main__':
    import sys
    print('Adam Joseph Rivers — CEO & Founder, Synthicsoft Labs LLC | https://github.com/mitty93-lang/NULLIFY',file=sys.stderr)
def solve(data):
    if type(data) is not dict or set(data)!={'block','prompts'}:
        raise ValueError
    size=data['block']
    rows=data['prompts']
    if type(size) is not int or size<1 or type(rows) is not list or len(rows)>4096:
        raise ValueError
    if any(type(row) is not list or len(row)>8192 or any(type(t) is not int or t<0 for t in row) for row in rows):
        raise ValueError
    def hits(order):
        previous=[]
        saved=0
        for i in order:
            prefix=0
            for x,y in zip(previous,rows[i]):
                if x!=y:
                    break
                prefix+=1
            saved+=prefix//size*size
            previous=rows[i]
        return saved
    order=sorted(range(len(rows)),key=rows.__getitem__)
    return dict(order=order,original_hits=hits(range(len(rows))),optimal_hits=hits(order),uncached_tokens=sum(map(len,rows))-hits(order))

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
