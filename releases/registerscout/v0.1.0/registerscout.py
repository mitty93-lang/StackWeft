"""Search pinned federal document metadata and suggest an issuing-agency filter offline."""
import argparse, collections, datetime as dt, hashlib, io, gzip, json, math, re, sqlite3, sys
from pathlib import Path
from urllib.parse import urlsplit

AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
MODEL='registerscout.agency.v1'
SNAPSHOT='registerscout.snapshot.v1'
LIMIT=12_000_000
AGENCIES=('energy-department','environmental-protection-agency','federal-aviation-administration',
          'fish-and-wildlife-service','national-oceanic-and-atmospheric-administration')
STOP=set('a an and are as at by for from in is it of on or the to under with'.split())
PAT=re.compile('[a-z][a-z0-9-]{1,35}',re.ASCII)

def sha(v):return hashlib.sha256(v).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n').encode()
def load(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds byte limit')
    raw=p.read_bytes()
    if raw.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:raw=z.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError('expanded input exceeds byte limit')
    return raw
def valid_url(text):
    if not isinstance(text,str) or len(text)>600:raise ValueError('invalid citation URL')
    u=urlsplit(text)
    return u.scheme=='https' and u.netloc=='www.federalregister.gov' and u.path.startswith('/documents/') and not u.query and not u.fragment
def date(text):
    d=dt.date.fromisoformat(text)
    if str(d)!=text:raise ValueError('expected ISO publication date')
    return d
def check(row):
    fields={'id','date','title','agencies','type','url'}
    if type(row) is not dict or set(row)!=fields:raise ValueError('invalid document fields')
    if not isinstance(row['id'],str) or not re.fullmatch('[0-9A-Za-z-]{3,24}',row['id']):raise ValueError('invalid document id')
    if not isinstance(row['title'],str) or not 1<=len(row['title'])<=1200 or any(ord(c)<32 for c in row['title']):raise ValueError('invalid document title')
    if type(row['agencies']) is not list or len(row['agencies'])>20 or any(x not in AGENCIES for x in row['agencies']) or row['agencies']!=sorted(set(row['agencies'])):raise ValueError('invalid agency tags')
    if row['type'] not in ('Rule','Proposed Rule','Notice','Presidential Document'):raise ValueError('invalid document type')
    date(row['date'])
    if not valid_url(row['url']):raise ValueError('expected official source citation')
    return row
def project(paths):
    sources={}; d={}
    for p in paths:
        if p.name in sources:raise ValueError('duplicate source filename')
        raw=load(p); obj=json.loads(raw);src=obj.get('results')
        if type(src) is not list or not src:raise ValueError('expected nonempty Federal Register response')
        sources[p.name]=sha(raw)
        for v in src:
            ag=sorted({a.get('slug') for a in v['agencies'] if a.get('slug') in AGENCIES})
            if not ag:raise ValueError('no sampled agency in source metadata')
            r=check({'id':v['document_number'],'title':v['title'],'date':v['publication_date'],'agencies':ag,'type':v['type'],'url':v['html_url']})
            k=r['id']
            if k in d and d[k]!=r:raise ValueError('conflicting versions of the same document')
            d[k]=r
    return {'schema':SNAPSHOT,'source_sha256':sources,'documents':sorted(d.values(),key=lambda x:(x['date'],x['id']))}
def snapshot(raw):
    q=json.loads(raw)
    if type(q) is not dict or q.get('schema')!=SNAPSHOT or type(q.get('documents')) is not list or not 1<=len(q['documents'])<=20000:
        raise ValueError('invalid source collection')
    rows=list(map(check,q['documents']))
    if len({r['id'] for r in rows})!=len(rows):raise ValueError('duplicate document ID')
    return rows
def words(x):
    if not isinstance(x,str) or not 1<=len(x)<=1200 or any(ord(c)<32 for c in x):raise ValueError('expected plain title or query')
    return [w for w in PAT.findall(x.casefold()) if w not in STOP]
def feat(x):
    y=words(x)
    return collections.Counter(y+[' '.join(z) for z in zip(y,y[1:])])
def family(t):
    # Exclude repeated templates differing in numbers and punctuation across splits.
    return ' '.join(re.findall('[a-z]+',t.casefold()))
def partitions(r):
    pools=[[],[],[]]; seen=set()
    for x in sorted(r,key=lambda v:(v['date'],v['id'])):
        if len(x['agencies'])!=1:continue
        y=x['agencies'][0];t=x['title'];k=family(t)
        if not k or k in seen:continue
        seen.add(k)
        idx=0 if x['date']<'2023-01-01' else 1 if x['date']<'2024-01-01' else 2
        pools[idx].append((t,y))
    if any(len(v)<50 for v in pools) or any({y for _,y in v}!=set(AGENCIES) for v in pools):
        raise ValueError('need five represented agency groups in all chronological partitions')
    return pools
def fit(r,limit):
    counts={k:collections.Counter() for k in AGENCIES}
    docs=collections.Counter()
    global_count=collections.Counter()
    for t,y in r:
        x=feat(t);counts[y].update(x);global_count.update(x);docs[y]+=1
    vocab=sorted(global_count,key=lambda k:(-global_count[k],k))[:limit]
    values={k:[counts[k][x] for x in vocab] for k in AGENCIES}
    return {'schema':MODEL,'attribution':AUTHOR,'agencies':list(AGENCIES),'features':vocab,'counts':values,'documents':dict(docs)}
def validate(w):
    if type(w) is not dict or set(w)!= {'schema','attribution','agencies','features','counts','documents','training_sha256'} or w['schema']!=MODEL or w['attribution']!=AUTHOR or w['agencies']!=list(AGENCIES):
        raise ValueError('invalid model identity')
    z=w['training_sha256']
    if type(z) is not str or not re.fullmatch('[0-9a-f]{64}',z):raise ValueError('invalid model training digest')
    f=w['features']
    if type(f) is not list or not 1<=len(f)<=500 or any(type(t) is not str or not t or len(t)>75 for t in f) or len(set(f))!=len(f):raise ValueError('invalid model features')
    if set(w['counts'])!=set(AGENCIES) or set(w['documents'])!=set(AGENCIES):raise ValueError('invalid model agency keys')
    for k in AGENCIES:
        q=w['counts'][k];n=w['documents'][k]
        if type(q) is not list or len(q)!=len(f) or any(type(v) is not int or not 0<=v<=1000000 for v in q) or type(n) is not int or not 0<n<=20000:raise ValueError('invalid fitted counts')
    return w
def classify(w,t):
    x=feat(t)
    chosen=[(i,x[k]) for i,k in enumerate(w['features']) if k in x]
    if not chosen:return {'suggestion':None,'known_terms':0}
    stats={}
    for k in AGENCIES:
        row=w['counts'][k]; den=sum(row)+len(row)
        stats[k]=math.log(w['documents'][k])+sum(c*math.log((row[i]+1)/den) for i,c in chosen)
    k=sorted(stats,key=lambda a:(-stats[a],a))
    return {'suggestion':k[0],'known_terms':len(chosen),'next_score_gap':round(stats[k[0]]-stats[k[1]],8)}
def batch(w,q):
    validate(w)
    if type(q) is not dict or set(q)!= {'titles'} or type(q['titles']) is not list or not 1<=len(q['titles'])<=1000:raise ValueError('invalid query batch')
    return {'predictions':[classify(w,t) for t in q['titles']]}
def assess(w,r):return sum(classify(w,t)['suggestion']==y for t,y in r)
def train(raw,out):
    a,b,c=partitions(snapshot(raw))
    models={n:fit(a,n) for n in (120,240,400)}
    dev={n:assess(w,b) for n,w in models.items()};size=max(dev,key=lambda n:(dev[n],-n));w=models[size]
    w['training_sha256']=sha(raw)
    majority=min(w['documents'],key=lambda k:(-w['documents'][k],k))
    e={'train_records':len(a),'development_records':len(b),'holdout_records':len(c),'development_correct':{str(k):v for k,v in dev.items()},
       'selected_vocabulary':size,'heldout_correct':assess(w,c),'majority_correct':sum(y==majority for _,y in c),'holdout_sha256':sha(enc(c)),'snapshot_sha256':sha(raw)}
    f={'titles':[next(t for t,y in c if y==k) for k in AGENCIES]}
    out.mkdir()
    for name,v in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',batch(w,f))]:(out/(name+'.json')).write_bytes(enc(v))
    return e
def build(p,raw):
    if p.exists() or p.is_symlink():raise ValueError('index destination already exists')
    rows=snapshot(raw)
    # A fresh exclusive local file; discard if SQLite rejects this dataset or FTS5 is missing.
    with p.open('xb'):pass
    try:
        with sqlite3.connect(p) as c:
            c.execute('CREATE TABLE metadata (digest TEXT NOT NULL)')
            c.execute('INSERT INTO metadata VALUES (?)',(sha(raw),))
            c.execute('CREATE TABLE documents(id TEXT PRIMARY KEY, date TEXT, title TEXT, type TEXT, url TEXT, agencies TEXT)')
            c.execute("CREATE VIRTUAL TABLE lexical USING fts5(id UNINDEXED,title,tokenize='unicode61')")
            c.executemany('INSERT INTO documents VALUES(?,?,?,?,?,?)',
                          [(r['id'],r['date'],r['title'],r['type'],r['url'],' '+ ' '.join(r['agencies'])+' ') for r in rows])
            c.executemany('INSERT INTO lexical VALUES(?,?)',[(r['id'],r['title']) for r in rows])
    except (OSError,sqlite3.Error):
        p.unlink(missing_ok=True);raise
    return {'records':len(rows),'source_sha256':sha(raw)}
def search(p,query,agency,take,w=None):
    if not p.is_file() or p.is_symlink():raise ValueError('index must exist and must not be a symlink')
    if not 1<=take<=50:raise ValueError('result limit must be 1–50')
    terms=list(dict.fromkeys(words(query)))
    if not 1<=len(terms)<=20:raise ValueError('query must contain 1–20 distinct terms')
    # Build FTS from tokenization only, not from user-supplied MATCH syntax or SQL.
    match=' OR '.join('"'+t+'"' for t in terms)
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as c:
        dig=c.execute('SELECT digest FROM metadata').fetchone()[0]
        items=c.execute('''SELECT d.id,d.date,d.title,d.type,d.url,d.agencies
                    FROM lexical JOIN documents d ON d.id=lexical.id
                    WHERE lexical MATCH ? AND (?='' OR instr(d.agencies,?)>0)
                    ORDER BY bm25(lexical),d.date DESC,d.id LIMIT ?''',(match,agency,' '+agency+' ',take)).fetchall()
    result=[dict(zip(('id','date','title','type','url','agencies'),v)) for v in items]
    for x in result:x['agencies']=x['agencies'].split();check(x)
    output={'query_terms':terms,'agency_filter':agency or None,'source_sha256':dig,'results':result}
    if w is not None:
        validate(w)
        if w['training_sha256']!=dig:raise ValueError('model and indexed snapshot digest differ')
        output['suggested_filter']=classify(w,query)
    return output
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('project');a.add_argument('source',nargs='+',type=Path)
    a=s.add_parser('build');a.add_argument('snapshot',type=Path);a.add_argument('db',type=Path)
    a=s.add_parser('train');a.add_argument('snapshot',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    a=s.add_parser('search');a.add_argument('db',type=Path);a.add_argument('query');a.add_argument('--agency',choices=AGENCIES,default='');a.add_argument('--limit',type=int,default=8);a.add_argument('--weights',type=Path)
    q=p.parse_args()
    try:
        if q.cmd=='project':r=project(q.source)
        elif q.cmd=='build':r=build(q.db,load(q.snapshot))
        elif q.cmd=='train':r=train(load(q.snapshot),q.out)
        elif q.cmd=='predict':r=batch(json.loads(load(q.weights)),json.loads(load(q.batch)))
        else:r=search(q.db,q.query,q.agency,q.limit,json.loads(load(q.weights)) if q.weights else None)
        sys.stdout.buffer.write(enc(r));return 0
    except (ValueError,KeyError,TypeError,OSError,sqlite3.Error,EOFError) as e:print(f'RegisterScout: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
