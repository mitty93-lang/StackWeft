"""VectorDock: exact persistent local vector collections (cosine, L2, dot)."""
import argparse, collections, csv, datetime as dt, hashlib, io, json, math
from pathlib import Path
import re, sqlite3, statistics as st, sys, zipfile
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
METRICS=('cosine','l2','dot')
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}')
def enc(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def rid(s):
 if not isinstance(s,str) or not ID.fullmatch(s):raise ValueError('invalid collection/item ID')
 return s
def exact(x):
 if type(x) not in (int,float) or not math.isfinite(x) or abs(x)>1e12:raise ValueError('invalid finite coordinate')
 return float(x)
def vector(x,d,metric):
 if not isinstance(x,list) or len(x)!=d:raise ValueError('vector dimension mismatch')
 v=[exact(z) for z in x]
 if metric=='cosine' and not any(v):raise ValueError('zero-norm vector invalid for cosine')
 return v
def md(x):
 if not isinstance(x,dict) or len(x)>32:raise ValueError('expected bounded scalar metadata')
 for k,v in x.items():
  rid(k)
  if not isinstance(v,(str,int,float,bool,type(None))) or (isinstance(v,str) and len(v)>256):raise ValueError('invalid metadata')
  if type(v) in (int,float):exact(v)
 return x
def dbopen(p,write=True):
 if write:
  c=sqlite3.connect(p,timeout=3);c.execute('PRAGMA foreign_keys=ON')
  c.execute('CREATE TABLE IF NOT EXISTS collections(name TEXT PRIMARY KEY,dims INTEGER NOT NULL,metric TEXT NOT NULL)')
  c.execute('CREATE TABLE IF NOT EXISTS items(collection TEXT NOT NULL,id TEXT NOT NULL,vec TEXT NOT NULL,meta TEXT NOT NULL,PRIMARY KEY(collection,id),FOREIGN KEY(collection) REFERENCES collections(name))')
  return c
 return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=3)
def config(c,n):
 rid(n);r=c.execute('SELECT dims,metric FROM collections WHERE name=?',(n,)).fetchone()
 if r is None:raise ValueError('collection not found')
 return r
def create(c,n,d,m):
 rid(n)
 if type(d) is not int or not 1<=d<=512 or m not in METRICS:raise ValueError('invalid collection dimension or metric')
 with c:c.execute('INSERT INTO collections VALUES(?,?,?)',(n,d,m))
 return {'name':n,'dimension':d,'metric':m}
def put(c,n,x):
 if not isinstance(x,list) or not 1<=len(x)<=10000:raise ValueError('invalid batch size')
 d,m=config(c,n);clean=[];seen=set()
 for a in x:
  if not isinstance(a,dict) or set(a)!={'id','vector','metadata'}:raise ValueError('bad vector record')
  k=rid(a['id'])
  if k in seen:raise ValueError('duplicate item in batch')
  seen.add(k);clean.append((n,k,enc(vector(a['vector'],d,m)),enc(md(a['metadata']))))
 with c:c.executemany('INSERT INTO items VALUES(?,?,?,?) ON CONFLICT(collection,id) DO UPDATE SET vec=excluded.vec,meta=excluded.meta',clean)
 return {'collection':n,'upserted':len(clean)}
def dist(a,b,m):
 if m=='l2':return math.sqrt(sum((x-y)**2 for x,y in zip(a,b)))
 d=sum(x*y for x,y in zip(a,b))
 return -d if m=='dot' else 1-max(-1,min(1,d/(math.hypot(*a)*math.hypot(*b))))
def rank(items,q,m,k,where):
 if type(k) is not int or not 1<=k<=1000:raise ValueError('invalid top-k')
 md(where);out=[]
 for row in items:
  tags=row['metadata']
  if any(a not in tags or type(v)!=type(tags[a]) or tags[a]!=v for a,v in where.items()):continue
  d=dist(q,row['vector'],m)
  out.append((d,row['id'],tags))
 return [{'id':i,'distance':round(d,10),'metadata':z} for d,i,z in sorted(out,key=lambda r:(r[0],r[1]))[:k]]
def query(c,n,q,k,where):
 d,m=config(c,n)
 rows=({'id':i,'vector':json.loads(v),'metadata':json.loads(t)} for i,v,t in c.execute('SELECT id,vec,meta FROM items WHERE collection=?',(n,)))
 return {'metric':m,'collection':n,'hits':rank(rows,vector(q,d,m),m,k,where)}
def delete(c,n,k):
 config(c,n);rid(k)
 with c:cur=c.execute('DELETE FROM items WHERE collection=? AND id=?',(n,k))
 return {'deleted':cur.rowcount}
def loadjson(p):
 if p.stat().st_size>25_000_000:raise ValueError('JSON too large')
 return json.loads(p.read_text(encoding='utf8'))
def datasource(p):
 if p.stat().st_size>10_000_000:raise ValueError('archive too large')
 raw=p.read_bytes()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  match=[i for i in z.infolist() if i.filename.rsplit('/',1)[-1]=='eighthr.data']
  if len(match)!=1 or match[0].file_size>5_000_000:raise ValueError('wrong source archive')
  b=z.read(match[0])
 rows=[]
 for a in csv.reader(io.StringIO(b.decode('ascii',errors='strict'))):
  if not a or not a[0].strip():continue
  if len(a)!=74:raise ValueError('unexpected station row width '+str(len(a)))
  day=dt.datetime.strptime(a[0].strip(),'%m/%d/%Y').date().isoformat()
  if a[-1].strip() not in ('0','1','0.','1.'):raise ValueError('bad original class')
  cols=[]
  for v in a[1:-1]:
   v=v.strip();cols.append(None if v=='?' else exact(float(v)))
  rows.append((day,cols,int(float(a[-1]))))
 if len({r[0] for r in rows})!=len(rows):raise ValueError('duplicate observational date')
 return sha(raw),sha(b),rows
def encode_rows(rows,scales):
 return [{'id':ts,'vector':[round((v-c)/s,8) if v is not None else 0.0 for v,(j,c,s) in zip([a[k] for k,_,_ in scales],scales)],
   'metadata':{'year':int(ts[:4]),'observed_label':label}} for ts,a,label in rows]
def sample(rows):
 by=collections.defaultdict(list)
 for r in rows:by[(r[0][:4],r[2])].append(r)
 return sorted(x for (_,y),v in by.items() for x in sorted(v,key=lambda r:sha(r[0].encode()))[:(18 if y else 38)])
def train(p,out):
 raw,inner,rows=datasource(p)
 a=[r for r in rows if r[0][:4]<'2003'];b=[r for r in rows if r[0][:4]=='2003'];test=[r for r in rows if r[0][:4]=='2004']
 if not a or not b or not test:raise ValueError('missing temporal split')
 cols=[]
 for i in range(72):
  vals=[r[1][i] for r in a if r[1][i] is not None]
  if len(vals)>=len(a)*0.85 and st.pstdev(vals)>0:cols.append(i)
 if len(cols)<20:raise ValueError('too few sufficiently observed features')
 def scales(x):
  return [[i,round(st.median(v),8),round(st.pstdev(v),8)] for i in cols if (v:=[r[1][i] for r in x if r[1][i] is not None])]
 # Evaluate retrospective nearest neighbors, never train/query with the observed outcome feature.
 def qualify(x,t,sc):
  encd=encode_rows(sample(x),sc);q=encode_rows(t,sc);checks={}
  for m in ('cosine','l2'):
   correct=0;tp=0;positive=sum(v['metadata']['observed_label'] for v in q);fp=0
   for row in q:
    vv=row['vector']
    if m=='cosine' and not any(vv):continue
    hits=rank([r for r in encd if m!='cosine' or any(r['vector'])],vv,m,3,{})
    y=row['metadata']['observed_label'];yhat=int(sum(h['metadata']['observed_label'] for h in hits)>=2)
    correct+=yhat==y;tp+=bool(yhat and y);fp+=bool(yhat and not y)
   checks[m]={'correct':correct,'positive':positive,'true_positive':tp,'false_positive':fp,'rows':len(q)}
  return checks
 dv=qualify(a,b,scales(a));best=min(dv,key=lambda m:(-dv[m]['true_positive']+dv[m]['false_positive']/3,-dv[m]['correct'],m))
 final=scales(a+b); items=encode_rows(sample(a+b),final); tests=qualify(a+b,test,final)
 w={'schema':'vectordock.weights.v1','attribution':AUTHOR,'selected':best,'scales':final,'vectors':items}
 ev={'source_sha256':raw,'measurement_sha256':inner,'initial_fit':len(a),'development':len(b),'holdout':len(test),'holdout_sha256':sha(enc(test).encode()),'selected':best,'development_metrics':dv,'heldout_metrics':tests,'majority_correct':sum(r[2]==0 for r in test),'dimensions':len(final),'reference_vectors':len(items)}
 q=encode_rows(test[:2],final)[0]['vector']; fixture=items[:32]
 with sqlite3.connect(':memory:') as c:
  c.execute('CREATE TABLE collections(name TEXT PRIMARY KEY,dims INTEGER NOT NULL,metric TEXT NOT NULL)')
  c.execute('CREATE TABLE items(collection TEXT NOT NULL,id TEXT NOT NULL,vec TEXT NOT NULL,meta TEXT NOT NULL,PRIMARY KEY(collection,id))')
  create(c,'ozone-archive',len(final),best);put(c,'ozone-archive',fixture)
  expected=query(c,'ozone-archive',q,5,{'year':1998})
 out.mkdir()
 for n,x in [('weights',w),('evaluation',ev),("fixture-batch",fixture),('fixture-query',q),('fixture-result',expected)]:
  (out/(n+'.json')).write_text(enc(x),encoding='utf-8')
 return ev
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('train');a.add_argument('archive',type=Path);a.add_argument('out',type=Path)
 for mode in ('create','upsert','query','delete','list','import-model'):
  a=s.add_parser(mode);a.add_argument('db',type=Path)
  if mode!='list':a.add_argument('name')
  if mode=='create':a.add_argument('dim',type=int);a.add_argument('metric',choices=METRICS)
  if mode in ('upsert','query','import-model'):a.add_argument('payload',type=Path)
  if mode=='query':a.add_argument('--top',type=int,default=5);a.add_argument('--where',default='{}')
  if mode=='delete':a.add_argument('id')
 o=p.parse_args()
 try:
  if o.cmd=='train':v=train(o.archive,o.out)
  else:
   c=dbopen(o.db,o.cmd not in ('query','list'))
   try:
    if o.cmd=='create':v=create(c,o.name,o.dim,o.metric)
    elif o.cmd=='upsert':v=put(c,o.name,loadjson(o.payload))
    elif o.cmd=='import-model':
     z=loadjson(o.payload); d,m=config(c,o.name)
     if z['schema']!='vectordock.weights.v1' or z['attribution']!=AUTHOR or len(z['scales'])!=d or z['selected']!=m:
      raise ValueError('weights identity, metric or dimension mismatch')
     v=put(c,o.name,z['vectors'])
    elif o.cmd=='query':v=query(c,o.name,loadjson(o.payload),o.top,json.loads(o.where))
    elif o.cmd=='delete':v=delete(c,o.name,o.id)
    else:v=[{'name':n,'dimension':d,'metric':m} for n,d,m in c.execute('SELECT name,dims,metric FROM collections ORDER BY name')]
   finally:c.close()
  print(enc(v),end='');return 0
 except (ValueError,KeyError,TypeError,ArithmeticError,OSError,sqlite3.Error,zipfile.BadZipFile) as e:print(f'VectorDock: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

