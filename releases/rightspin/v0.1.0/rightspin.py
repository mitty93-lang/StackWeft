"""RightsPin: offline registry evidence classification and missing-rights triage."""
import argparse, collections, gzip, hashlib, json, math, re, sys
from pathlib import Path
from urllib.parse import urlsplit
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SCHEMA='rightspin.rights.v1'
MODEL='rightspin.triage.v1'
CAP=16_000_000
KNOWN={}
for family in ('BY','BY-SA','BY-ND','BY-NC','BY-NC-SA','BY-NC-ND'):
    for version in ('2.0','2.5','3.0','4.0'):
        key=f'cc-{family.lower()}-{version}';KNOWN[key]=key.upper()
for key,title in [('cc0-1.0','CC0-1.0'),('mit','MIT'),('apache-2.0','Apache-2.0'),('odc-by-1.0','ODC-By-1.0'),('odbl-1.0','ODbL-1.0'),('pddl-1.0','PDDL-1.0'),('bsd-2-clause','BSD-2-Clause'),('bsd-3-clause','BSD-3-Clause'),('gpl-3.0-only','GPL-3.0-only'),('gpl-2.0-only','GPL-2.0-only'),('mpl-2.0','MPL-2.0'),('isc','ISC'),('unlicense','Unlicense')]:
    KNOWN[key]=title

def sha(x):return hashlib.sha256(x).hexdigest()
def encode(x):return (json.dumps(x,sort_keys=True,allow_nan=False,indent=2,ensure_ascii=False)+'\n').encode()
def read(p):
    if p.stat().st_size>CAP:raise ValueError('JSON byte limit exceeded')
    return p.read_bytes()
def snapshot_bytes(p):
    blob=read(p)
    if not blob.startswith(b'\x1f\x8b'):return blob
    from io import BytesIO
    with gzip.GzipFile(fileobj=BytesIO(blob)) as z:
        out=z.read(CAP+1)
    if len(out)>CAP:raise ValueError('snapshot exceeds uncompressed byte limit')
    return out
def parse(blob):
    def unique(pairs):
        y={}
        for k,v in pairs:
            if k in y:raise ValueError('duplicate JSON field')
            y[k]=v
        return y
    return json.loads(blob,object_pairs_hook=unique)
def clean(v):
    if not isinstance(v,str):raise ValueError('rights fields must be strings')
    return ' '.join(v.split())
def uri(s):
    if not s:return None
    try:q=urlsplit(s)
    except ValueError:return None
    if q.scheme not in ('http','https') or q.username or q.password or q.query or q.fragment:return None
    host=q.netloc.lower(); path=q.path.lower().strip('/')
    if host in ('creativecommons.org','www.creativecommons.org'):
        match=re.fullmatch(r'licenses/(by(?:-nc)?(?:-sa|-nd)?)/(2\.0|2\.5|3\.0|4\.0)(?:/(?:legalcode|deed(?:\.[a-z-]+)?))?',path)
        if match:return KNOWN.get('cc-'+'-'.join(match.groups()))
        if path in ('publicdomain/zero/1.0','publicdomain/zero/1.0/legalcode','publicdomain/zero/1.0/deed.en'):return 'CC0-1.0'
    if host=='spdx.org' and path.startswith('licenses/'):
        return KNOWN.get(path.removeprefix('licenses/').removesuffix('.html'))
    return None
def rows(doc):
    if type(doc) is not dict or type(doc.get('data')) is not list or not 1<=len(doc['data'])<=10000:
        raise ValueError('expected DataCite DOI list response')
    for entry in doc['data']:
        if type(entry) is not dict or type(entry.get('attributes')) is not dict:raise ValueError('missing DOI attributes')
        y=entry['attributes']; doi=y.get('doi','')
        if type(doi) is not str or len(doi)>500 or not re.fullmatch(r'10\.\d{4,9}/[^\s]+',doi):raise ValueError('malformed DOI')
        yield doi.lower(),y
def declarations(a):
    values=a.get('rightsList') or []
    if not isinstance(values,list) or len(values)>100:raise ValueError('malformed rightsList')
    for x in values:
        if type(x) is not dict:raise ValueError('invalid rights entry')
        ix=clean(x.get('rightsIdentifier') or '')
        us=clean(x.get('rightsUri') or '')
        text=clean(x.get('rights') or '')
        ids=sorted({v for v in (KNOWN.get(ix.lower()),uri(us)) if v})
        yield {'identifier':ix,'uri':us,'literal':text,'normalized':ids,
               'disagrees':len(ids)>1,'unrecognized':bool(ix and ix.lower() not in KNOWN or us and not uri(us))}
def verdict(ds):
    if not ds or not any(d['identifier'] or d['uri'] or d['literal'] for d in ds):return 'missing'
    if any(x['disagrees'] for x in ds):return 'conflict'
    names={key for d in ds for key in d['normalized']}
    if len(names)>1:return 'multiple'
    if not names:return 'unrecognized'
    if any(x['unrecognized'] or not x['normalized'] for x in ds):return 'mixed'
    return 'explicit'
def audit(blob):
    output=[]; seen=set()
    for d,a in rows(parse(blob)):
        if d in seen:raise ValueError('duplicate DOI in source')
        seen.add(d); ds=list(declarations(a))
        output.append({'doi':d,'status':verdict(ds),'declarations':ds,'evidence_sha256':sha(encode(ds))})
    return {'schema':SCHEMA,'attribution':ATTR,'source_sha256':sha(blob),'counts':dict(collections.Counter(x['status'] for x in output)),'records':output}
def features(a):
    # No names, free text, data content, DOI prefixes or rights fields are features.
    def n(k):
        val=a.get(k,[])
        return min(len(val),9) if isinstance(val,list) else 0
    pub=a.get('publicationYear',0)
    return [int(isinstance(pub,int) and pub>=2022), n('subjects'),n('contributors'),n('relatedIdentifiers'),n('descriptions'),n('dates'),n('formats'),int(bool(a.get('language'))),n('fundingReferences'),n('identifiers')]
def project(inputs):
    u={};counts={}
    for p in inputs:
        if p.name in counts:raise ValueError('duplicate source filename')
        archive=read(p);counts[p.name]=sha(archive)
        for d,a in rows(parse(archive)):
            g=d.split('/')[0]
            # Hashes are dedup/group keys, never predictors.
            rid=sha(d.encode());group=sha(g.encode())
            state=verdict(list(declarations(a)))
            val={'group':group,'x':features(a),'target':int(state=='explicit')}
            if rid in u and u[rid]!=val:raise ValueError('source pages disagree on same DOI')
            u[rid]=val
    return {'schema':'rightspin.snapshot.v1','data_license':'CC0-1.0','records':list(u.values()),'input_sha256':counts}
def vector(x):
    if type(x) is not list or len(x)!=10 or any(type(v) is not int or not 0<=v<=9 for v in x):
        raise ValueError('expected ten bounded count/flag inputs')
    if x[0]>1 or x[7]>1:raise ValueError('flags must be zero or one')
    return x
def tokens(x):return [f'{i}:{min(3,v)}' for i,v in enumerate(vector(x))]
def fit(a):
    y=[sum(d['target']==i for d in a) for i in range(2)]
    c=[collections.Counter(),collections.Counter()]
    for d in a:c[d['target']].update(tokens(d['x']))
    return {'schema':MODEL,'attribution':ATTR,'count':y,'counts':list(map(dict,c))}
def validate(w):
    if not isinstance(w,dict) or set(w)!= {'schema','attribution','count','counts'} or w['schema']!=MODEL or w['attribution']!=ATTR:
        raise ValueError('invalid model schema')
    if type(w['count']) is not list or len(w['count'])!=2 or any(type(i) is not int or not 0<i<=1000000 for i in w['count']) or type(w['counts']) is not list or len(w['counts'])!=2:
        raise ValueError('invalid class observations')
    for n,d in zip(w['count'],w['counts']):
        if type(d) is not dict or any(not re.fullmatch(r'[0-9]:[0-3]',k) or type(v) is not int or not 0<v<=n for k,v in d.items()):
            raise ValueError('invalid model count')
    return w
def predict(w,x):
    validate(w)
    t=tokens(x)
    s=[math.log(n+1)+sum(math.log((d.get(k,0)+1)/(n+4)) for k in t) for n,d in zip(w['count'],w['counts'])]
    logodds=round(s[1]-s[0],9)
    return {'likely_explicit':logodds>=0,'log_odds':logodds}
def train(raw,out):
    d=parse(raw)
    if not isinstance(d,dict) or d.get('schema')!='rightspin.snapshot.v1' or type(d.get('records')) is not list:
        raise ValueError('invalid training snapshot')
    records=d['records'];counts=collections.Counter(c.get('group') for c in records)
    if len(records)<200 or len(counts)<6:raise ValueError('not enough measured DOI groups')
    for c in records:
        if type(c) is not dict or set(c)!= {'group','x','target'} or not re.fullmatch('[0-9a-f]{64}',c['group']) or type(c['target']) is not int or c['target'] not in (0,1):
            raise ValueError('invalid measurement row')
        vector(c['x'])
    g=sorted(counts); test=set(g[::4])
    a=[r for r in records if r['group'] not in test];b=[r for r in records if r['group'] in test]
    w=fit(a); c=collections.Counter()
    for row in b:
        y=row['target'];p=int(predict(w,row['x'])['likely_explicit']);c[f'{y}{p}']+=1
    cmp=int(w['count'][1]>w['count'][0]); e={'snapshot_sha256':sha(raw),'train_rows':len(a),'train_groups':len(g)-len(test),'heldout_rows':len(b),'heldout_groups':len(test),'heldout_sha256':sha(encode(b)),'correct':c['00']+c['11'],'majority_correct':sum(x['target']==cmp for x in b),'confusion':dict(c)}
    x={'vectors':[row['x'] for row in b[:6]]}
    out.mkdir()
    for k,obj in [('weights',w),('evaluation',e),('fixture',x),('fixture-result',{'predictions':[predict(w,r) for r in x['vectors']]})]:(out/(k+'.json')).write_bytes(encode(obj))
    return e
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('audit');a.add_argument('input',type=Path);a.add_argument('--pin');a.add_argument('--gate',action='store_true');a.add_argument('--allow',action='append',default=[])
    a=s.add_parser('project');a.add_argument('inputs',nargs='+',type=Path)
    a=s.add_parser('train');a.add_argument('snapshot',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    args=p.parse_args()
    try:
        c=args.cmd;failure=False
        if c=='audit':
            data=read(args.input)
            if args.pin and sha(data)!=args.pin:raise ValueError('input SHA-256 mismatch')
            q=audit(data)
            allowed={KNOWN.get(x.lower()) for x in args.allow}
            if None in allowed:raise ValueError('unsupported policy license identifier')
            denied=[r['doi'] for r in q['records'] if r['status']!='explicit'
                    or (allowed and any(i not in allowed for d in r['declarations'] for i in d['normalized']))]
            q['policy']={'allow':sorted(allowed),'needs_review':denied}
            failure=args.gate and bool(denied)
        elif c=='project':q=project(args.inputs)
        elif c=='train':q=train(snapshot_bytes(args.snapshot),args.out)
        else:
            w=parse(read(args.weights));batch=parse(read(args.batch))
            if type(batch) is not dict or set(batch)!= {'vectors'} or type(batch['vectors']) is not list or not 1<=len(batch['vectors'])<=5000:raise ValueError('invalid batch')
            q={'predictions':[predict(w,v) for v in batch['vectors']]}
        sys.stdout.buffer.write(encode(q));return int(failure)
    except (ValueError,KeyError,TypeError,OSError,EOFError) as e:print(f'RightsPin: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
