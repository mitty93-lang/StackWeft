"""FleetFuelDesk: certified configuration reconciliation and fleet reports."""
import argparse,csv,hashlib,io,json,math,re,sqlite3,statistics as st,sys,zipfile
from collections import defaultdict
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
MODES=('pooled','engine','vehicle','combined')
def enc(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False,ensure_ascii=False)+'\n'
def h(b):return hashlib.sha256(b).hexdigest()
def data(p):
 if p.stat().st_size>25_000_000:raise ValueError('source archive too large')
 raw=p.read_bytes()
 if raw.startswith(b'PK'):
  with zipfile.ZipFile(io.BytesIO(raw)) as z:
   j=[i for i in z.infolist() if i.filename.rsplit('/',1)[-1]=='vehicles.csv']
   if len(j)!=1 or j[0].file_size>80_000_000:raise ValueError('wrong DOE/EPA ZIP')
   b=z.read(j[0])
 else:b=raw
 r=[]
 for a in csv.DictReader(io.StringIO(b.decode('utf-8-sig',errors='strict'))):
  y=int(a['year'])
  if not 1995<=y<=2014 or a['fuelType1']!='Regular Gasoline' or a['fuelType'] not in ('Regular','Regular Gasoline') or not a['displ'] or not a['cylinders'] or not a['drive'] or not a['trany']:continue
  v=dict(id=int(a['id']),year=y,make=a['make'],model=a['model'],drive=a['drive'],vehicle=a['VClass'],trans=a['trany'].split(' (')[0],cyl=int(float(a['cylinders'])),size=float(a['displ']),mpg=int(a['comb08']))
  if v['mpg']>0 and v['size']>0 and v['cyl']>0:r.append(v)
 if len({x['id'] for x in r})!=len(r):raise ValueError('duplicate certified ID')
 return h(raw),h(b),sorted(r,key=lambda x:(x['year'],x['id']))
def group(r):return tuple(r[k] for k in ('make','model','drive','trans','cyl','size'))
def key(r,m):
 if m=='engine':return 'engine|'+str(r['cyl'])+'|'+str(int(r['size']))
 if m=='vehicle':return 'vehicle|'+r['vehicle']+'|'+r['drive']
 if m=='combined':return 'combined|'+key(r,'vehicle')+'|'+key(r,'engine')
 return 'pooled'
def fit(rows):
 d=defaultdict(list)
 for r in rows:
  for m in MODES:d[key(r,m)].append(r['mpg'])
 return {k:st.median(v) for k,v in d.items() if len(v)>=7}
def prediction(r,m,w):return w.get(key(r,m),w.get(key(r,'engine'),w['pooled'])) if m=='combined' else w.get(key(r,m),w['pooled'])
def score(rows,w):return {m:round(st.mean(abs(r['mpg']-prediction(r,m,w)) for r in rows),8) for m in MODES}
def load(p):
 if p.stat().st_size>15_000_000:raise ValueError('JSON too large')
 return json.loads(p.read_bytes())
def config(x):
 needed={'id','year','make','model','drive','vehicle','trans','cyl','size','mpg'}
 if not isinstance(x,dict) or set(x)!=needed:raise ValueError('invalid configuration fields')
 if any(type(x[k]) is not int or x[k]<=0 for k in ('id','year','cyl','mpg')) or not 1995<=x['year']<=2014 or x['cyl']>16 or x['mpg']>100 or type(x['size']) not in (int,float) or not 0<x['size']<=12:raise ValueError('invalid certified numeric field')
 if any(not isinstance(x[k],str) or not 1<=len(x[k])<=120 or any(ord(c)<32 for c in x[k]) for k in ('make','model','drive','vehicle','trans')):raise ValueError('invalid certified label')
 return x
def connect(p,write):
 if not write:return sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True,timeout=3)
 c=sqlite3.connect(p,timeout=3);c.execute('PRAGMA foreign_keys=ON')
 c.execute('CREATE TABLE IF NOT EXISTS specs(id INTEGER PRIMARY KEY,json TEXT NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS roster(asset TEXT PRIMARY KEY,id INTEGER NOT NULL,FOREIGN KEY(id) REFERENCES specs(id))')
 return c
def specs(c,rows):
 if not isinstance(rows,list) or not 1<=len(rows)<=100000:raise ValueError('invalid fixture batch size')
 seen=set();q=[]
 for x in rows:
  x=config(x);i=x['id']
  if i in seen:raise ValueError('duplicate certified ID in batch')
  seen.add(i);q.append((i,enc(x)))
 with c:
  c.execute('BEGIN IMMEDIATE')
  for id_,value in q:
   z=c.execute('SELECT json FROM specs WHERE id=?',(id_,)).fetchone()
   if z is not None and z[0]!=value:raise ValueError('conflicting certified configuration; keep existing archive')
   if z is None:c.execute('INSERT INTO specs VALUES(?,?)',(id_,value))
 return {'certified_configurations':len(q)}
def register(c,rows):
 if not isinstance(rows,list) or not 1<=len(rows)<=100000:raise ValueError('invalid roster batch')
 seen=set();q=[]
 for r in rows:
  if not isinstance(r,dict) or set(r)!={'asset','certified_id'} or not isinstance(r['asset'],str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,95}',r['asset']) or type(r['certified_id']) is not int:raise ValueError('invalid roster entry')
  if r['asset'] in seen:raise ValueError('duplicate asset in batch')
  seen.add(r['asset']);q.append((r['asset'],r['certified_id']))
 with c:c.executemany('INSERT INTO roster VALUES(?,?) ON CONFLICT(asset) DO UPDATE SET id=excluded.id',q)
 return {'registered':len(rows)}
def report(c,w,pin):
 if w['attribution']!=AUTHOR or w['schema']!='fleetfueldesk.weights.v1' or w['selected'] not in MODES:raise ValueError('bad model')
 out=[]
 for asset,s in c.execute('SELECT r.asset,s.json FROM roster r JOIN specs s ON r.id=s.id ORDER BY r.asset'):
  r=config(json.loads(s));m=prediction(r,w['selected'],w['coefficients'])
  out.append({'asset':asset,'certified_id':r['id'],'name':r['make']+' '+r['model'],'model_year':r['year'],
   'certified_combined_mpg':r['mpg'],'archival_reference_mpg':m,'certified_us_gallons_per_100_miles':round(100/r['mpg'],6)})
 if not out:raise ValueError('no roster rows')
 return {'weights_sha256':pin,'scope':'historical certified configurations, not actual fleet consumption','vehicles':out}
def train(src,out):
 pin,inner,r=data(src);a=[q for q in r if q['year']<=2008];b=[q for q in r if 2009<=q['year']<=2011]
 allfit=a+b;seen={group(x) for x in allfit};test=[q for q in r if q['year']>=2012 and group(q) not in seen]
 if min(map(len,(a,b,test)))<100:raise ValueError('insufficient source groups')
 ds=score(b,fit(a));chosen=min(ds,key=lambda k:(ds[k],MODES.index(k)));w={'schema':'fleetfueldesk.weights.v1','attribution':AUTHOR,'source_sha256':pin,'selected':chosen,'coefficients':fit(allfit)}
 ev={'source_sha256':pin,'member_sha256':inner,'fit_rows':len(a),'development_rows':len(b),'refit_rows':len(allfit),'heldout_rows':len(test),'heldout_groups':len({group(q) for q in test}),
     'heldout_sha256':h(enc(test).encode()),'development_mae':ds,'holdout_mae':score(test,w['coefficients']),'selected':chosen}
 x=test[:16]; roster=[{'asset':'epa-'+str(q['id']),'certified_id':q['id']} for q in x]
 c=sqlite3.connect(':memory:');c.execute('PRAGMA foreign_keys=ON');c.execute('CREATE TABLE specs(id INTEGER PRIMARY KEY,json TEXT NOT NULL)');c.execute('CREATE TABLE roster(asset TEXT PRIMARY KEY,id INTEGER NOT NULL,FOREIGN KEY(id) REFERENCES specs(id))')
 specs(c,x);register(c,roster);wbytes=enc(w).encode()
 out.mkdir()
 for k,v in [('weights',w),('evaluation',ev),('fixture-specs',x),('fixture-roster',roster),('fixture-report',report(c,w,h(wbytes)))]:
  (out/(k+'.json')).write_text(enc(v),encoding='utf-8')
 return ev
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 for mode in ('train','import','register','report'):
  a=s.add_parser(mode);a.add_argument('first',type=Path);a.add_argument('second',type=Path)
 a=s.add_parser('extract');a.add_argument('first',type=Path);a.add_argument('year',type=int)
 o=p.parse_args()
 try:
  if o.cmd=='train':v=train(o.first,o.second)
  elif o.cmd=='extract':
   if not 1995<=o.year<=2014:raise ValueError('unsupported extraction year')
   _,_,r=data(o.first);v=[q for q in r if q['year']==o.year]
  else:
   c=connect(o.first,o.cmd!='report')
   try:
    q=load(o.second)
    v=specs(c,q) if o.cmd=='import' else register(c,q) if o.cmd=='register' else report(c,q,h(o.second.read_bytes()))
   finally:c.close()
  print(enc(v),end='');return 0
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,sqlite3.Error,zipfile.BadZipFile) as e:print(f'FleetFuelDesk: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

