"""GateSpool: local policy-bound inference route, cache, quotas and receipts."""
import argparse,csv,hashlib,io,json,math,re,sqlite3,statistics as st,sys,zipfile
from pathlib import Path
from collections import Counter
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}')
def enc(x):return json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n'
def h(b):return hashlib.sha256(b).hexdigest()
def d(x):return h(enc(x).encode())
def read(p):
 if p.stat().st_size>10_000_000:raise ValueError('JSON too large')
 b=p.read_bytes();return h(b),json.loads(b)
def vec(v,n):
 if not isinstance(v,list) or len(v)!=n or any(type(z) not in (int,float) or not math.isfinite(z) or abs(z)>100000 for z in v):raise ValueError('invalid model vector')
 return [float(x) for x in v]
def source(p):
 if p.stat().st_size>10_000_000:raise ValueError('source too large')
 raw=p.read_bytes();rows={}
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  for split in ('training','testing'):
   a=[i for i in z.infolist() if re.search(split+r'.*\.csv$',i.filename.rsplit('/',1)[-1],re.I)]
   if len(a)!=1 or a[0].file_size>5_000_000:raise ValueError('missing UCI split')
   b=z.read(a[0]);r=list(csv.reader(io.StringIO(b.decode('utf-8-sig'))))
   x=[]
   for row in r[1:]:
    if not row:continue
    label=row[0].strip()
    if not re.fullmatch('[A-Za-z]+',label):raise ValueError('invalid class')
    q=vec([float(v) for v in row[1:]],len(r[0])-1);x.append((q,label))
   rows[split]=(h(b),x)
 return h(raw),rows
def fit(rows):
 names=sorted({y for x,y in rows}); n=len(rows[0][0]); scales=[round(st.pstdev(x[i] for x,y in rows),9) or 1 for i in range(n)]
 centers={l:[round(st.mean(x[i] for x,y in rows if y==l),9) for i in range(n)] for l in names}
 return {'centers':centers,'scale':scales,'majority':Counter(y for x,y in rows).most_common(1)[0][0]}
def infer(m,v,mode):
 if mode=='majority':return m['majority']
 use=range(len(v)) if mode=='multi' else range(min(9,len(v)))
 return min(m['centers'],key=lambda k:(math.fsum(((v[i]-m['centers'][k][i])/m['scale'][i])**2 for i in use),k))
def scores(row,m):
 return {k:sum(infer(m,x,k)==y for x,y in row) for k in ('multi','first-nine','majority')}
def write(p,x):p.write_text(enc(x),encoding='utf8')
def check_id(s):
 if not isinstance(s,str) or not ID.fullmatch(s):raise ValueError('invalid route/request ID')
 return s
def policy(x,wh,w):
 if not isinstance(x,dict) or set(x)!={'schema','route','max_new_calls','dimension','weights_sha256'} or x['schema']!='gatespool.policy.v1' or x['weights_sha256']!=wh or type(x['max_new_calls']) is not int or not 1<=x['max_new_calls']<=100000 or x['dimension']!=len(w['fitted']['scale']) or w['attribution']!=AUTHOR or w['mode'] not in ('multi','first-nine'):raise ValueError('policy/model binding mismatch')
 check_id(x['route']);return d(x)
def schema(c):
 c.execute('CREATE TABLE IF NOT EXISTS binding(pin TEXT PRIMARY KEY)')
 c.execute('CREATE TABLE IF NOT EXISTS calls(id TEXT PRIMARY KEY,key TEXT NOT NULL,label TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS cache(key TEXT PRIMARY KEY,label TEXT NOT NULL)')
def execute(c,p,w,wh,rows):
 ph=policy(p,wh,w)
 if not isinstance(rows,list) or not 1<=len(rows)<=5000:raise ValueError('invalid request batch')
 data=[];ids=set()
 for x in rows:
  if not isinstance(x,dict) or set(x)!={'id','route','vector'}:raise ValueError('malformed request')
  name=check_id(x['id'])
  if name in ids or x['route']!=p['route']:raise ValueError('duplicate request or unknown route')
  ids.add(name);v=vec(x['vector'],p['dimension']);data.append((name,d(v),v))
 out=[]
 c.execute('BEGIN IMMEDIATE')
 try:
  schema(c)
  old=c.execute('SELECT pin FROM binding').fetchone()
  if old and old[0]!=ph:raise ValueError('database has different policy binding')
  if old is None:c.execute('INSERT INTO binding VALUES(?)',(ph,))
  n=c.execute('SELECT count(*) FROM calls').fetchone()[0]
  for i,key,v in data:
   a=c.execute('SELECT key,label FROM calls WHERE id=?',(i,)).fetchone()
   if a:
    if a[0]!=key:raise ValueError('replayed ID with conflicting input')
    state='replay';label=a[1]
   else:
    if n>=p['max_new_calls']:raise ValueError('call budget exhausted')
    a=c.execute('SELECT label FROM cache WHERE key=?',(key,)).fetchone()
    if a:state='cache';label=a[0]
    else:
     label=infer(w['fitted'],v,w['mode']);state='inference'
     c.execute('INSERT INTO cache VALUES(?,?)',(key,label))
    c.execute('INSERT INTO calls VALUES(?,?,?)',(i,key,label));n+=1
   out.append({'id':i,'input_sha256':key,'class':label,'state':state})
  c.commit()
 except Exception:
  c.rollback();raise
 return {'policy_sha256':ph,'weights_sha256':wh,'route':p['route'],'used':n,'requests':out}
def train(p,out):
 sh,u=source(p);a=u['training'][1];b=u['testing'][1]
 seen={tuple(x) for x,y in a}; te=[(x,y) for x,y in b if tuple(x) not in seen]
 f=[r for i,r in enumerate(a) if i%5];v=[r for i,r in enumerate(a) if not i%5]
 if min(len(f),len(v),len(te))<10:raise ValueError('insufficient official split')
 ds=scores(v,fit(f));mode=max(('multi','first-nine'),key=lambda k:(ds[k],k))
 m=fit(a);w={'attribution':AUTHOR,'mode':mode,'fitted':m,'source_sha256':sh}
 e={'source_sha256':sh,'member_sha256':{k:v[0] for k,v in u.items()},'fit_rows':len(f),'development_rows':len(v),'refit_rows':len(a),'heldout_rows':len(te),'heldout_sha256':d(te),'dropped_overlap':len(b)-len(te),'selected':mode,'development':ds,'holdout':scores(te,m)}
 wh=d(w);pc={'schema':'gatespool.policy.v1','route':'forest-archive','max_new_calls':16,'dimension':len(te[0][0]),'weights_sha256':wh}
 a=[{'id':f'case-{i+1}','route':pc['route'],'vector':x} for i,(x,y) in enumerate(te[:8])]
 a+=[{**a[0],'id':'cache-repeat'}]
 c=sqlite3.connect(':memory:');st1=execute(c,pc,w,wh,a);st2=execute(c,pc,w,wh,a)
 out.mkdir()
 for k,v in [('weights',w),('evaluation',e),('fixture-policy',pc),('fixture-input',a),('fixture-first',st1),('fixture-replay',st2)]:write(out/(k+'.json'),v)
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('train');a.add_argument('input',type=Path);a.add_argument('output',type=Path)
 a=s.add_parser('invoke');a.add_argument('db',type=Path);a.add_argument('policy',type=Path);a.add_argument('weights',type=Path);a.add_argument('requests',type=Path)
 a=s.add_parser('extract');a.add_argument('input',type=Path);a.add_argument('route');a.add_argument('--limit',type=int,default=325)
 z=p.parse_args()
 try:
  if z.cmd=='train':r=train(z.input,z.output)
  elif z.cmd=='extract':
   check_id(z.route);_,u=source(z.input);rr=u['testing'][1]
   if not 1<=z.limit<=len(rr):raise ValueError('invalid extraction size')
   r=[{'id':f'archive-{i+1}','route':z.route,'vector':x} for i,(x,_) in enumerate(rr[:z.limit])]
  else:
   _,pc=read(z.policy);pin,w=read(z.weights);_,rr=read(z.requests)
   with sqlite3.connect(z.db,timeout=3) as c:r=execute(c,pc,w,pin,rr)
  print(enc(r),end='');return 0
 except (TypeError,ValueError,KeyError,OSError,ArithmeticError,sqlite3.Error,zipfile.BadZipFile) as e:print(f'GateSpool: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

