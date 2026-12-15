"""Offline exact SPDX branch selection against an explicitly approved project policy."""
import argparse,hashlib,json,re,sys
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
TABLES=Path(__file__).parent/'data'
LIMIT=4096
TOKEN=re.compile(r'\(|\)|\+|[A-Za-z0-9][A-Za-z0-9.\-]*(?::[A-Za-z0-9][A-Za-z0-9.\-]*)?')
def dump(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(p,digest):
    if not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest):raise ValueError('invalid expected SHA-256')
    if not p.is_file() or p.stat().st_size>2_000_000:raise ValueError('missing or oversized evidence file')
    b=p.read_bytes()
    if sha(b)!=digest:raise ValueError('evidence SHA-256 mismatch')
    def unique(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate evidence field')
            d[k]=v
        return d
    return json.loads(b,object_pairs_hook=unique)
def spdx():
    a=load(TABLES/'licenses.json','17dcb776f7fb7c404483d81ac88859be4fd8d76a2653fd4dc20ea61446250632')
    b=load(TABLES/'exceptions.json','8e174f4993d504f5b5d694225f8c1679d1e13cea493ab93bdcf717e478aa090a')
    if a['licenseListVersion']!=b['licenseListVersion']:raise ValueError('incompatible authoritative SPDX tables')
    return a['licenseListVersion'],{x['licenseId'] for x in a['licenses']},{x['licenseExceptionId'] for x in b['exceptions']}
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
def evaluate(e,p):
    ver,licenses,exceptions=spdx()
    if not isinstance(p,dict) or set(p)!={'schema','approved','denied'} or p['schema']!='licenseweft.policy.v1':raise ValueError('unsupported policy')
    def atoms(names):
        if not isinstance(names,list) or len(names)>250 or len(set(names))!=len(names):raise ValueError('invalid duplicate policy terms')
        for n in names:
            v=branches(n,licenses,exceptions)
            if v!=[[n]] or n.startswith(('LicenseRef-','DocumentRef-')):raise ValueError('policy terms must be exact listed license atoms')
        return set(names)
    ok,deny=atoms(p['approved']),atoms(p['denied'])
    if ok&deny:raise ValueError('same atom approved and denied')
    if not isinstance(e,dict) or set(e)!={'schema','packages'} or e['schema']!='licenseweft.manifest.v1' or not isinstance(e['packages'],list) or not 1<=len(e['packages'])<=400:
        raise ValueError('unsupported package manifest')
    entries=[];seen=set()
    for v in e['packages']:
        if set(v)!={'name','version','source','source_sha256','expression'} or any(not isinstance(v[k],str) or not re.fullmatch('[A-Za-z0-9_.+-]{1,90}',v[k]) for k in ['name','version']) or not isinstance(v['source'],str) or not re.fullmatch('[a-f0-9]{64}',v['source_sha256']):
            raise ValueError('unbound package evidence')
        key=(v['name'],v['version'])
        if key in seen:raise ValueError('duplicate package version declaration')
        seen.add(key)
        try:
            opts=branches(v['expression'],licenses,exceptions)
            statuses=[{'terms':a,'blocked':sorted(set(a)&deny),'unreviewed':sorted(set(a)-ok-deny)} for a in opts]
            ready=[q['terms'] for q in statuses if not q['blocked'] and not q['unreviewed']]
            state='ELIGIBLE' if ready else 'HOLD'
            row={'decision':state,'selected':ready[0] if ready else None,'alternatives':statuses}
        except ValueError as exc:
            row={'decision':'HOLD','selected':None,'reason':str(exc),'alternatives':[]}
        entries.append({**v,**row})
    return {'schema':'licenseweft.result.v1','status':'PASS' if all(x['decision']=='ELIGIBLE' for x in entries) else 'HOLD',
        'spdx_license_list_version':ver,'credit':CREDIT,'packages':entries,'scope':'Matches declared metadata to operator policy only; no license interpretation, obligations or permission determination.'}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('manifest',type=Path);p.add_argument('policy',type=Path);p.add_argument('--manifest-sha256',required=True);p.add_argument('--policy-sha256',required=True);a=p.parse_args()
    try:
        r=evaluate(load(a.manifest,a.manifest_sha256),load(a.policy,a.policy_sha256))
        sys.stdout.buffer.write(dump(r));return 3 if r['status']=='HOLD' else 0
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
        print(f'licenseweft: {exc}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
