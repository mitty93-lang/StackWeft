"""Exact pure parser sections selected from pinned upstream source; no real licensing tables or policy workflow."""
import re
LIMIT=4096

TOKEN=re.compile(r'\(|\)|\+|[A-Za-z0-9][A-Za-z0-9.\-]*(?::[A-Za-z0-9][A-Za-z0-9.\-]*)?')

def lex(s):
    if not isinstance(s,str) or not s or len(s)>1500:raise ValueError('missing or excessive expression')
    out=[];i=0
    while i<len(s):
        if s[i] in ' \t\n\r':i+=1;continue
        m=TOKEN.match(s,i)
        if not m:raise ValueError('unsupported SPDX token')
        token=m.group()
        if token=='+' and (i==0 or s[i-1].isspace()):raise ValueError('postfix + must attach to a license ID')
        out.append(token);i=m.end()
    if not out or len(out)>160:raise ValueError('invalid token count')
    return out

def branches(s,licenses,exceptions):
    t=lex(s);i=0
    def take(v=None):
        nonlocal i
        if i==len(t) or (v is not None and t[i]!=v):raise ValueError('incomplete or unexpected SPDX term')
        val=t[i];i+=1;return val
    def maybe(v):
        nonlocal i
        if i<len(t) and t[i]==v:i+=1;return True
        return False
    def primary(depth):
        if depth>24:raise ValueError('expression nesting exceeds bound')
        if maybe('('):d=parse_or(depth+1);take(')');return d
        k=take()
        ref=bool(re.fullmatch(r'(?:DocumentRef-[A-Za-z0-9.-]+:)?LicenseRef-[A-Za-z0-9.-]+',k))
        if k not in licenses and not ref:raise ValueError('unknown or non-normative SPDX identifier')
        if maybe('+'):
            if ref or k.endswith('+'):raise ValueError('invalid later-version term')
            k+='+'
        if maybe('WITH'):
            q=take()
            if ref or q not in exceptions:raise ValueError('unknown or unsupported exception')
            k+=' WITH '+q
        return {frozenset([k])}
    def parse_and(depth):
        d=primary(depth)
        while maybe('AND'):
            r=primary(depth)
            if len(d)*len(r)>LIMIT:raise ValueError('too many simultaneous alternative branches')
            d={a|b for a in d for b in r}
        return d
    def parse_or(depth):
        d=parse_and(depth)
        while maybe('OR'):
            d|=parse_and(depth)
            if len(d)>LIMIT:raise ValueError('too many alternative branches')
        return d
    o=parse_or(0)
    if i!=len(t):raise ValueError('trailing or unsupported SPDX terms')
    return sorted((sorted(x) for x in o),key=lambda q:(len(q),q))
