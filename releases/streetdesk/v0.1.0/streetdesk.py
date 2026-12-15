"""Forecast aggregate service-request intake and review capacity offline."""
import argparse, csv, datetime as dt, hashlib, io, json, math, statistics, sys
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SCHEMA='streetdesk.intake.v1'
DAY=dt.timedelta(days=1)
RECIPES=('weekly-shape','seasonal-shape','blend')
FIELDS=('day','requests')
LIMIT=3_000_000

def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds 3 MB')
    return p.read_bytes()
def safe_int(s,cap):
    if isinstance(s,bool) or len(str(s))>10 or not str(s).isascii() or not str(s).isdecimal():
        raise ValueError('expected non-negative integer')
    n=int(s)
    if n>cap:raise ValueError('count exceeds configured bound')
    return n
def day(v):
    n=dt.date.fromisoformat(v)
    if n.isoformat()!=v:raise ValueError('expected YYYY-MM-DD')
    return n
def rows(raw):
    reader=csv.reader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
    if next(reader,None)!=list(FIELDS):raise ValueError('expected day,requests CSV header')
    out=[]
    for row in reader:
        if len(row)!=2:raise ValueError('expected exactly two columns')
        d,n=day(row[0]),safe_int(row[1],1000000)
        if out and d!=out[-1][0]+DAY:raise ValueError('daily history has gap, duplicate or wrong ordering')
        out.append((d,n))
    if not 56<=len(out)<=20000:raise ValueError('need 56 to 20,000 contiguous daily counts')
    return out
def project(files):
    records=[];pins={}
    for p in files:
        if p.name in pins:raise ValueError('duplicate source file name')
        raw=read(p);pins[p.name]=sha(raw);doc=json.loads(raw)
        if type(doc) is not list or not doc:raise ValueError('expected NYC aggregate JSON response')
        for row in doc:
            if type(row) is not dict or set(row)!={'day','requests'} or not isinstance(row['day'],str):
                raise ValueError('invalid API row')
            k=row['day']
            if k[10:]!='T00:00:00.000':raise ValueError('unexpected local midnight text')
            records.append((day(k[:10]),safe_int(row['requests'],1000000)))
    buf=io.StringIO(); writer=csv.writer(buf,lineterminator='\n');writer.writerow(FIELDS)
    writer.writerows((d.isoformat(),v) for d,v in sorted(records))
    cooked=buf.getvalue().encode();rows(cooked)
    return cooked,pins
def robust(xs):return statistics.median(xs)
def parameters(a):
    # Normalize weekday shape within each observed rolling seven-day week.
    full=[a[i:i+7] for i in range(0,len(a)-6,7)]
    weekday=[[] for _ in range(7)]
    by_season=[[] for _ in range(12)]
    for ix,w in enumerate(full):
        daily=robust([v for _,v in w]) or 1
        for d,v in w:weekday[d.weekday()].append(v/daily)
        if ix>=4:
            recent=robust([v for week in full[ix-4:ix] for _,v in week]) or 1
            by_season[w[3][0].month-1].append(daily/recent)
    shape=[round(robust(x),9) for x in weekday]
    seasonal=[round((len(x)*robust(x)+8)/(len(x)+8),9) if x else 1.0 for x in by_season]
    return {'weekday':shape,'monthly':seasonal}
def validate(w):
    if type(w) is not dict or set(w)!={'schema','attribution','source_sha256','recipe','weekday','monthly','reserve'}:
        raise ValueError('unexpected model fields')
    if w['schema']!=SCHEMA or w['attribution']!=AUTHOR or w['recipe'] not in RECIPES:raise ValueError('model identity mismatch')
    for k,ln in [('weekday',7),('monthly',12)]:
        r=w[k]
        if type(r) is not list or len(r)!=ln or any(type(v) not in (int,float) or not 0.02<=v<=20 for v in r):
            raise ValueError('invalid temporal shape parameters')
    if type(w['reserve']) is not int or not 0<=w['reserve']<=1000000:
        raise ValueError('invalid reserve')
    q=w['source_sha256']
    if type(q) is not str or len(q)!=64 or any(x not in '0123456789abcdef' for x in q):
        raise ValueError('invalid source digest')
    return w
def value(a, d, w, k):
    wd=d.weekday()
    trailing=[v for h,v in a[-28:] if h.weekday()==wd]
    prev=trailing[-1]
    if k=='same-weekday':return prev
    if k=='weekday-median':return round(robust(trailing))
    num=robust([v for _,v in a[-28:]])*w['weekday'][wd]
    if k in ('seasonal-shape','blend'):num*=w['monthly'][d.month-1]
    if k=='blend':num=(num+robust(trailing))/2
    return max(0,round(num))
def replay(a,from_,through,w,k):
    errors=[];genuine=[]
    for i,(d,v) in enumerate(a):
        if i<56 or d.weekday()!=0 or d<from_ or d+6*DAY>through or i+7>len(a):continue
        for f,c in a[i:i+7]:
            pred=value(a[i-28:i],f,w,k);errors.append(c-pred);genuine.append((f.isoformat(),c,pred))
    if not errors:raise ValueError('no complete forecast weeks')
    return errors,genuine
def summary(errors):
    n=len(errors)
    return {'rows':n,'mae':round(statistics.mean(map(abs,errors)),7),'bias':round(-statistics.mean(errors),7),'rmse':round(math.sqrt(statistics.mean(x*x for x in errors)),7)}
def train(raw,out):
    a=rows(raw)
    if (a[0][0],a[-1][0])!=(day('2014-01-01'),day('2019-12-31')):raise ValueError('expected exact historical benchmark interval')
    dev_start=day('2018-01-01'); dev_end=day('2018-12-31')
    model=parameters([r for r in a if r[0]<dev_start])
    dev={k:replay(a,dev_start,dev_end,model,k)[0] for k in RECIPES}
    keys=list(RECIPES)+['same-weekday','weekday-median']
    selected=min(RECIPES,key=lambda k:(summary(dev[k])['mae'],k))
    # An observed dev upper error quantile is a planning reserve, not a confidence promise.
    residual=sorted(dev[selected]);res=max(0,residual[math.ceil(.9*len(residual))-1])
    model.update({'schema':SCHEMA,'attribution':AUTHOR,'source_sha256':sha(raw),'recipe':selected,'reserve':res})
    test={k:replay(a,day('2019-01-01'),day('2019-12-31'),model,k) for k in keys}
    e={'fit_days':sum(d<dev_start for d,v in a),'development':{k:summary(v) for k,v in dev.items()},
       'heldout':{k:summary(v[0]) for k,v in test.items()},'heldout_sha256':sha(enc(test[selected][1])),
       'heldout_start':test[selected][1][0][0],'heldout_end':test[selected][1][-1][0],
       'reserve':res,'heldout_within_planning_reserve':sum(x<=res for x in test[selected][0]),'selected':selected}
    e['snapshot_sha256']=model['source_sha256'];out.mkdir()
    sample=a[-56:]; fixture='day,requests\n'+''.join(f'{d},{v}\n' for d,v in sample)
    (out/'fixture.csv').write_bytes(fixture.encode())
    for k,obj in [('weights',model),('evaluation',e),('fixture-result',plan(sample,model,7,160,selected))]:
        (out/(k+'.json')).write_bytes(enc(obj))
    return e
def plan(a,w,horizon,cap,method):
    validate(w)
    if not 1<=horizon<=7 or not 0<=cap<=1000000:raise ValueError('horizon must be 1–7 days and daily capacity 0–1,000,000')
    if method not in RECIPES+('same-weekday','weekday-median'):raise ValueError('unrecognized planning method')
    p=[]
    for i in range(1,horizon+1):
        d=a[-1][0]+i*DAY
        forecast=value(a,d,w,method);buffer=w['reserve'] if method==w['recipe'] else 0
        p.append({'day':d.isoformat(),'forecast_intake':forecast,'development_reserve':buffer,
                  'planned_intake':forecast+buffer,'daily_capacity':cap,'uncovered_intake':max(0,forecast+buffer-cap)})
    return {'scope':'aggregate workload only','last_observed_day':a[-1][0].isoformat(),'method':method,
            'capacity_total':horizon*cap,'projected_uncovered_intake':sum(x['uncovered_intake'] for x in p),'days':p}
def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='cmd',required=True)
    f=sub.add_parser('project');f.add_argument('source',nargs='+',type=Path)
    f=sub.add_parser('train');f.add_argument('history',type=Path);f.add_argument('out',type=Path)
    f=sub.add_parser('plan');f.add_argument('history',type=Path);f.add_argument('weights',type=Path);f.add_argument('--pin');f.add_argument('--horizon',type=int,default=7);f.add_argument('--capacity',type=int,required=True);f.add_argument('--method',choices=('fitted','same-weekday','weekday-median'),default='fitted');f.add_argument('--gate',action='store_true')
    q=parser.parse_args()
    try:
        failed=False
        if q.cmd=='project':
            x,_=project(q.source);sys.stdout.buffer.write(x);return 0
        if q.cmd=='train':x=train(read(q.history),q.out)
        else:
            raw=read(q.weights)
            if q.pin and sha(raw)!=q.pin:raise ValueError('weights SHA-256 mismatch')
            w=validate(json.loads(raw));k=w['recipe'] if q.method=='fitted' else q.method
            x=plan(rows(read(q.history)),w,q.horizon,q.capacity,k)
            failed=q.gate and x['projected_uncovered_intake']>0
        sys.stdout.buffer.write(enc(x));return int(failed)
    except (ValueError,TypeError,KeyError,OSError,OverflowError,csv.Error) as e:
        print(f'StreetDesk: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
