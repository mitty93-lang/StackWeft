"""Join actual GTFS fixed trips over one explicitly declared transfer and preserve service-day evidence."""
import argparse,csv,datetime as dt,hashlib,io,json,re,sys,zipfile
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
DAYS='monday tuesday wednesday thursday friday saturday sunday'.split()
def dump(d):return (json.dumps(d,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def date(s):
    if not isinstance(s,str) or not re.fullmatch(r'[0-9]{8}',s):raise ValueError('date must be YYYYMMDD')
    return dt.datetime.strptime(s,'%Y%m%d').date()
def tm(s):
    if not isinstance(s,str) or not re.fullmatch(r'[0-4][0-9]:[0-5][0-9]:[0-5][0-9]',s):raise ValueError('unsupported or malformed service-day clock')
    h,m,s=map(int,s.split(':'))
    if h>47:raise ValueError('service-day clock beyond 47:59:59')
    return h*3600+m*60+s
def time(s):return f'{s//3600:02}:{s//60%60:02}:{s%60:02}'
def load_plan(p):
    def unique(values):
       q={}
       for k,v in values:
          if k in q:raise ValueError('duplicate plan field')
          q[k]=v
       return q
    if p.stat().st_size>200000:raise ValueError('request too large')
    a=json.loads(p.read_bytes(),object_pairs_hook=unique)
    if set(a)!={'schema','feed_sha256','windows'} or a['schema']!='interline.plan.v1' or not re.fullmatch('[a-f0-9]{64}',a['feed_sha256']) or not isinstance(a['windows'],list) or not 1<=len(a['windows'])<=20:
       raise ValueError('invalid launch plan')
    return a
class Feed:
    def __init__(self,p,h):
       with p.open('rb') as f:b=f.read(30_000_001)
       if len(b)>30_000_000 or sha(b)!=h:raise ValueError('feed SHA-256 mismatch or file limit')
       self.zip=zipfile.ZipFile(io.BytesIO(b))
       n=self.zip.namelist()
       if len(set(n))!=len(n) or sum(q.file_size for q in self.zip.infolist())>80_000_000:
           raise ValueError('unbounded or duplicated GTFS archive records')
       self.names=set(n)
    def table(self,n,cols,optional=False):return list(self.rows(n,cols,optional))
    def rows(self,n,cols,optional=False):
       n=n+'.txt'
       if n not in self.names:
          if optional:return
          raise ValueError('missing '+n)
       with self.zip.open(n) as raw,io.TextIOWrapper(raw,encoding='utf-8-sig',newline='') as f:
          r=csv.DictReader(f)
          if not r.fieldnames or not set(cols)<=set(r.fieldnames) or len(r.fieldnames)!=len(set(r.fieldnames)):raise ValueError('malformed GTFS header '+n)
          for row in r:
             if None in row or any(row.get(k) is None for k in cols):raise ValueError('malformed GTFS row '+n)
             yield row
def records(rows,k):
    d={}
    for r in rows:
        v=r[k]
        if not v or v in d:raise ValueError('duplicate or missing '+k)
        d[v]=r
    return d
def services(f,d):
    w=DAYS[date(d).weekday()]
    cal=records(f.table('calendar',{*DAYS,'service_id','start_date','end_date'},True),'service_id')
    exceptions=f.table('calendar_dates',{'service_id','date','exception_type'},True)
    span=[r['date'] for r in exceptions]+[r[k] for r in cal.values() for k in ('start_date','end_date')]
    if not span or not min(span)<=d<=max(span):raise ValueError('date outside witnessed static feed range')
    active={k for k,r in cal.items() if r['start_date']<=d<=r['end_date'] and r[w]=='1'}
    seen=set()
    for row in exceptions:
        if row['date']!=d:continue
        k=row['service_id'];f0=row['exception_type']
        if k in seen or f0 not in ('1','2'):raise ValueError('ambiguous calendar exception')
        seen.add(k)
        if f0=='1':active.add(k)
        else:active.discard(k)
    return active
def permitted_transfer(rows,ta,tb,sa,sb,minimum):
    matches=[]
    for r in rows:
       if (r['from_stop_id'],r['to_stop_id'])!=(sa,sb):continue
       if any(r.get(k) and r[k]!=v for k,v in [('from_route_id',ta['route_id']),('to_route_id',tb['route_id']),('from_trip_id',ta['trip_id']),('to_trip_id',tb['trip_id'])]):continue
       if any(r.get(k) for k in ['from_route_id','to_route_id','from_trip_id','to_trip_id']):raise ValueError('unsupported route-specific transfer rule in selected connection')
       matches.append(r)
    if len(matches)>1:raise ValueError('ambiguous transfer rules on selected stops')
    if not matches:return minimum
    r=matches[0];q=r['transfer_type']
    if q=='3':return None
    if q=='0':return minimum
    if q=='2' and r.get('min_transfer_time','').isdigit():return max(minimum,int(r['min_transfer_time']))
    raise ValueError('unsupported timed or in-seat transfer rule')
def leg(events,start,end,trip,limit):
    ans=[]
    for j,a in enumerate(events):
       if a['stop_id']!=start or a.get('pickup_type','0') not in ('','0') or not a['departure_time']:continue
       for b in events[j+1:]:
          if b['stop_id']!=end or b.get('drop_off_type','0') not in ('','0') or not b['arrival_time']:continue
          depart,arrive=tm(a['departure_time']),tm(b['arrival_time'])
          if arrive<depart:raise ValueError('reversed selected leg times')
          if limit[0]<=depart<=limit[1]:ans.append((depart,arrive,trip,a['stop_sequence'],b['stop_sequence']))
    return ans
def audit(path,p):
    f=Feed(path,p['feed_sha256']); trips=records(f.table('trips',{'route_id','service_id','trip_id'}),'trip_id')
    stops=records(f.table('stops',{'stop_id','stop_name'}),'stop_id')
    routes=records(f.table('routes',{'route_id'}),'route_id')
    active_cache={q['service_date']:services(f,q['service_date']) for q in p['windows']}
    wanted={(r,q['service_date']) for q in p['windows'] for r in (q['first_route'],q['second_route'])}
    active_routes={}
    for r,d in wanted:active_routes.setdefault(r,set()).update(active_cache[d])
    selected={k for k,t in trips.items() if t['service_id'] in active_routes.get(t['route_id'],set())}
    timing=f.rows('stop_times',{'trip_id','stop_id','stop_sequence','arrival_time','departure_time'})
    frequency={x['trip_id'] for x in f.table('frequencies',{'trip_id'},True)}
    transfer=f.table('transfers',{'from_stop_id','to_stop_id','transfer_type'},True)
    keep={}
    for x in timing:
        if x['trip_id'] not in selected:continue
        if x['stop_id'] not in stops:raise ValueError('dangling selected stop times')
        keep.setdefault(x['trip_id'],[]).append(x)
    for a in keep.values():
        a.sort(key=lambda x:int(x['stop_sequence']))
        if len({int(x['stop_sequence']) for x in a})!=len(a):raise ValueError('duplicate sequence entry')
    required={'id','service_date','first_route','second_route','origin','transfer_from','transfer_to','destination','earliest','latest','minimum_seconds','maximum_seconds'}
    out=[];seen_ids=set()
    for q in p['windows']:
        if not isinstance(q,dict) or set(q)!=required or type(q['minimum_seconds']) is not int or type(q['maximum_seconds']) is not int or not 0<=q['minimum_seconds']<=q['maximum_seconds']<=7200:
            raise ValueError('invalid interchange window')
        if not isinstance(q['id'],str) or not re.fullmatch('[a-z0-9-]{1,64}',q['id']) or q['id'] in seen_ids:raise ValueError('invalid or duplicate window ID')
        seen_ids.add(q['id'])
        if q['first_route']==q['second_route'] or any(q[k] not in routes for k in ('first_route','second_route')) or any(q[k] not in stops for k in ('origin','transfer_from','transfer_to','destination')):
            raise ValueError('absent or unsupported route or stop')
        if q['origin']==q['transfer_from'] or q['transfer_to']==q['destination']:
            raise ValueError('a leg must span distinct stops')
        start,end=tm(q['earliest']),tm(q['latest'])
        if start>end:raise ValueError('reversed departure window')
        a,b=[],[]
        active=active_cache[q['service_date']]
        for k,t in trips.items():
          if t['service_id'] not in active or t['route_id'] not in (q['first_route'],q['second_route']):continue
          if k in frequency:raise ValueError('frequency-based service unsupported')
          if t['route_id']==q['first_route']:a+=leg(keep.get(k,[]),q['origin'],q['transfer_from'],k,(start,end))
          else:b+=leg(keep.get(k,[]),q['transfer_to'],q['destination'],k,(start,172799))
        if len(a)*len(b)>1_000_000:raise ValueError('connection search limit exceeded')
        candidates=[]
        def unpack(x):
            t=trips[x[2]]
            return {'trip_id':x[2],'route_id':t['route_id'],'departure':time(x[0]),'arrival':time(x[1]),'board_sequence':int(x[3]),'alight_sequence':int(x[4])}
        for u in a:
          for v in b:
            wait=v[0]-u[1]
            if not 0<=wait<=q['maximum_seconds']:continue
            m=permitted_transfer(transfer,trips[u[2]],trips[v[2]],q['transfer_from'],q['transfer_to'],q['minimum_seconds'])
            if m is not None and wait>=m:
               candidates.append((v[1],u[0],u[2],v[2],int(u[3]),int(v[3]),{'first':unpack(u),'second':unpack(v),'wait_seconds':wait,'required_minimum_seconds':m}))
        candidates.sort(key=lambda x:x[:-1])
        out.append({'id':q['id'],'service_date':q['service_date'],'first_legs_in_window':len(a),'second_legs':len(b),
          'connections':len(candidates),'earliest_five':[v[-1] for v in candidates[:5]],'status':'MATCH' if candidates else 'NO_SCHEDULED_CONNECTION'})
    return {'schema':'interline.report.v1','feed_sha256':p['feed_sha256'],'credit':CREDIT,'source_status':'pinned static schedule; not realtime, accessibility or guaranteed connection','windows':out}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('feed',type=Path);p.add_argument('plan',type=Path);a=p.parse_args()
    try:
      r=audit(a.feed,load_plan(a.plan));sys.stdout.buffer.write(dump(r));return 0 if all(w['connections'] for w in r['windows']) else 3
    except (ValueError,KeyError,TypeError,AttributeError,OSError,zipfile.BadZipFile,csv.Error) as e:
      print(f'interline: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
