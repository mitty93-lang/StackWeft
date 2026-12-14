"""CatalogWire: typed offline USGS FDSN archive client and metadata benchmark."""
import argparse, csv, dataclasses, datetime as dt, hashlib, json, math, re, statistics as st, sys
from pathlib import Path
from urllib.parse import urlencode
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
API='https://earthquake.usgs.gov/fdsnws/event/1/query'
COLS=('id','time','latitude','longitude','mag','depth','gap')
MODES=('depth','lat','lat_depth')
@dataclasses.dataclass(frozen=True)
class Event:
 id:str
 timestamp:str
 lat:float
 lon:float
 mag:float
 depth:float
 gap:float|None
def enc(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def day(v):return dt.date.fromisoformat(v)
def uri(start,end,m):
 a,b=day(start),day(end)
 if a>=b or (b-a).days>3653 or not 0<=m<=10: raise ValueError('invalid interval or magnitude')
 return API+'?'+urlencode(dict(format='csv',starttime=a.isoformat(),endtime=b.isoformat(),minmagnitude=m,eventtype='earthquake',orderby='time-asc'))
def read(p):
 if p.stat().st_size>30_000_000:raise ValueError('record file too large')
 events=[];seen=set()
 with p.open(encoding='utf-8-sig',newline='') as f:
  r=csv.DictReader(f,strict=True)
  if not set(COLS).issubset(r.fieldnames or []):raise ValueError('missing FDSN columns')
  for row in r:
   if None in row:raise ValueError('unexpected row width')
   i=row['id'];ts=row['time']
   if not re.fullmatch(r'[A-Za-z0-9_-]{3,100}',i) or i in seen:raise ValueError('invalid or duplicate event ID')
   seen.add(i)
   if not ts.endswith('Z'):raise ValueError('expected UTC measurement')
   dt.datetime.fromisoformat(ts[:-1]+'+00:00')
   a,b,m,d=map(float,(row['latitude'],row['longitude'],row['mag'],row['depth']))
   g=float(row['gap']) if row['gap'] else None
   if not all(math.isfinite(x) for x in (a,b,m,d)) or not (-90<=a<=90 and -180<=b<=180 and -10<=m<=12 and -50<=d<=900) or (g is not None and not 0<=g<=360):raise ValueError('invalid FDSN values')
   events.append(Event(i,ts,a,b,m,d,g))
 return events
def select(events,start,end,minimum):
 a,b=day(start),day(end)
 if a>b or not 0<=minimum<=10:raise ValueError('invalid filter bounds')
 return sorted((r for r in events if a<=day(r.timestamp[:10])<=b and r.mag>=minimum),key=lambda r:(r.timestamp,r.id))
def key(r,k):
 a=math.floor(r.lat/20)
 d=0 if r.depth<40 else 1 if r.depth<100 else 2 if r.depth<300 else 3
 return str(a if k=='lat' else d if k=='depth' else (a,d))
def fit(rows,k):
 g={}
 for r in rows:g.setdefault(key(r,k),[]).append(r.gap)
 return {'overall':st.median(r.gap for r in rows),'buckets':{i:st.median(v) for i,v in g.items() if len(v)>=8}}
def predict(r,k,m): return m['buckets'].get(key(r,k),m['overall'])
def loss(rows,k,m):return round(st.mean(abs(r.gap-predict(r,k,m)) for r in rows),8)
def describe(events,w,stamp):
 k=w['selected'];m=w['models'][k]
 return {'weights_sha256':stamp,'scope':'historical catalogue station-coverage metadata, not event/hazard estimation',
  'records':[dict(id=r.id,observed_gap=r.gap,reference_gap_deg=predict(r,k,m),reference_support=key(r,k) in m['buckets']) for r in events]}
def train(src,out):
 rows=read(src);groups=[[],[],[]]
 for r in rows:
  y=int(r.timestamp[:4])
  if y not in range(2018,2024):raise ValueError('unexpected frozen archive years')
  if r.gap is not None:groups[0 if y<=2021 else 1 if y==2022 else 2].append(r)
 tr,dev,held=groups
 if min(map(len,groups))<30:raise ValueError('inadequate complete records')
 scores={k:loss(dev,k,fit(tr,k)) for k in MODES}
 selected=min(scores,key=lambda k:(scores[k],k))
 models={k:fit(tr+dev,k) for k in MODES}
 w={'attribution':AUTHOR,'selected':selected,'models':models}
 m={'buckets':{},'overall':st.median(r.gap for r in tr+dev)}
 e={'source_sha256':sha(src.read_bytes()),'counts':list(map(len,groups)),'all_records':len(rows),'selected':selected,'development':scores,'holdout':{k:loss(held,k,v) for k,v in models.items()},'baseline':loss(held,'lat',m),'holdout_sha256':sha(enc([r.id for r in held]).encode())}
 out.mkdir()
 fixture=held[:16]
 with (out/'example.csv').open('x',newline='',encoding='utf-8') as f:
  a=csv.writer(f,lineterminator='\n');a.writerow(COLS)
  for r in fixture:a.writerow(dataclasses.astuple(r))
 for name,v in [('weights',w),('evaluation',e),('example-result',describe(fixture,w,sha(enc(w).encode())))]:
  (out/(name+'.json')).write_text(enc(v),encoding='utf-8')
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('uri');a.add_argument('start');a.add_argument('end');a.add_argument('m',type=float)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('inspect');a.add_argument('source',type=Path);a.add_argument('--weights',required=True,type=Path)
 a=s.add_parser('select');a.add_argument('source',type=Path);a.add_argument('start');a.add_argument('end');a.add_argument('m',type=float)
 z=p.parse_args()
 try:
  if z.cmd=='uri': result={'uri':uri(z.start,z.end,z.m)}
  elif z.cmd=='train':result=train(z.source,z.out)
  elif z.cmd=='select': result=[dataclasses.asdict(r) for r in select(read(z.source),z.start,z.end,z.m)]
  else:
   raw=z.weights.read_bytes();w=json.loads(raw)
   if w['attribution']!=AUTHOR or w['selected'] not in MODES:raise ValueError('invalid weights')
   result=describe(read(z.source),w,sha(raw))
  print(enc(result),end='');return 0
 except (ValueError,TypeError,KeyError,OSError,csv.Error) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

