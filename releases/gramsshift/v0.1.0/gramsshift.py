"""Plan one bounded workload with historical grid-intensity data and no control plane."""
import argparse, csv, datetime as dt, hashlib, json, math, statistics, sys, gzip, io
from pathlib import Path

ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
MODEL='gramsshift.profile.v1'
DATA='gramsshift.snapshot.v1'
SCHEMES=('historical-profile','adapted-profile','blended-history')
SOURCE='6699af69330f25e6fa95bbe193499eb0866698b0cfacd0aea41c6ff27468e1b3'
START='2022-11-01'
END='2023-04-01'
LIMIT=3_000_000
UTC=dt.timezone.utc
DAY=dt.timedelta(days=1)
SLOT=dt.timedelta(minutes=30)

def sha(x):return hashlib.sha256(x).hexdigest()
def enc(x):return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n').encode()
def load(p):
    if p.stat().st_size>LIMIT:raise ValueError('input exceeds 3 MB')
    raw=p.read_bytes()
    if raw.startswith(b'\x1f\x8b'):
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:raw=z.read(LIMIT+1)
        if len(raw)>LIMIT:raise ValueError('expanded data exceeds 3 MB')
    return raw
def fields(x,k):
    if type(x) is not dict or set(x)!=set(k):raise ValueError('invalid document fields')
def pin(x):
    if type(x) is not str or len(x)!=64 or any(c not in '0123456789abcdef' for c in x):raise ValueError('invalid digest')
def civil(s):
    d=dt.date.fromisoformat(s)
    if d.isoformat()!=s:raise ValueError('expected YYYY-MM-DD')
    return d
def project(p):
    if p.stat().st_size>90_000_000:raise ValueError('source exceeds 90 MB')
    with p.open('rb') as data:
        h=hashlib.file_digest(data,'sha256').hexdigest()
    if h!=SOURCE:raise ValueError('NESO source SHA-256 mismatch')
    count={}
    with p.open(newline='',encoding='utf-8-sig') as f:
        for r in csv.DictReader(f):
            k=r['DATETIME']
            if not START<=k[:10]<END:continue
            d=dt.datetime.fromisoformat(k)
            if d.tzinfo is not None or d.minute not in (0,30) or d.second or d.microsecond:raise ValueError('invalid official half-hour')
            v=float(r['CARBON_INTENSITY'])
            if not math.isfinite(v) or not v.is_integer() or not 0<=v<=2000 or d in count:raise ValueError('invalid NESO intensity')
            count[d]=int(v)
    n=(civil(END)-civil(START)).days*48; f=dt.datetime.fromisoformat(START)
    if sorted(count)!=[f+SLOT*i for i in range(n)]:raise ValueError('missing or unordered half-hour')
    return {'schema':DATA,'start':START,'end_exclusive':END,'source_sha256':h,'g_co2_per_kwh':[count[k] for k in sorted(count)]}
def snapshot(b):
    x=json.loads(b)
    fields(x,('schema','start','end_exclusive','source_sha256','g_co2_per_kwh'))
    a=civil(x['start']);z=civil(x['end_exclusive']); vals=x['g_co2_per_kwh'];pin(x['source_sha256'])
    if x['schema']!=DATA or type(vals) is not list or not 7<=(z-a).days<=3650 or len(vals)!=(z-a).days*48:
        raise ValueError('invalid snapshot interval or intensity count')
    if any(type(v) is not int or not 0<=v<=2000 for v in vals):raise ValueError('invalid grid intensity values')
    return a,z,[vals[i:i+48] for i in range(0,len(vals),48)],x['source_sha256']
def daytype(d):return int(d.weekday()>=5)
def profile(rows,n,start):
    og=[[],[]]
    for i,y in enumerate(rows[:n]):og[daytype(start+i*DAY)].append(y)
    return [[round(statistics.median(col),6) for col in zip(*x)] for x in og]
def predict(p,ds,i,a,method):
    if method=='same-time-yesterday':return a[i-1]
    if method=='same-time-last-week':return a[i-7]
    today=p[daytype(ds)]
    if method!='historical-profile':
        error=[v-base for j in range(i-7,i) for v,base in zip(a[j],p[daytype(ds-(i-j)*DAY)])]
        adj=statistics.median(error)
        today=[max(0,v+adj) for v in today]
    if method=='blended-history':
        today=[(v+x)/2 for v,x in zip(today,a[i-7])]
    return [round(v) for v in today]
def evaluate(p,days,rows,a,b,m):
    es=[]; observations=[]
    for i in range(a,b):
        y=rows[i];d=days+i*DAY;fo=predict(p,d,i,rows,m)
        es.extend(abs(x-y) for x,y in zip(fo,y));observations.append((d.isoformat(),y,fo))
    return {'slots':len(es),'mae_g_per_kwh':round(statistics.mean(es),8)},observations
def fit(raw,out):
    start,end,a,src=snapshot(raw)
    if (start!=civil(START) or end!=civil(END) or src!=SOURCE):raise ValueError('expected exact benchmark period and pin')
    j=(civil('2023-01-01')-start).days;k=(civil('2023-02-01')-start).days
    p=profile(a,j,start);dev={m:evaluate(p,start,a,j,k,m)[0] for m in SCHEMES}
    choice=min(SCHEMES,key=lambda m:dev[m]['mae_g_per_kwh'])
    baselines=('same-time-yesterday','same-time-last-week')
    hold={m:evaluate(p,start,a,k,len(a),m) for m in (choice,)+baselines}
    w={'schema':MODEL,'attribution':ATTR,'profile':p,'method':choice,'snapshot_sha256':sha(raw),'source_sha256':src}
    e={'fit_days':j,'development_days':k-j,'heldout_days':len(a)-k,'development':dev,
       'holdout':{m:q[0] for m,q in hold.items()},'method':choice,
       'holdout_sha256':sha(enc(hold[choice][1])),'snapshot_sha256':w['snapshot_sha256']}
    f={'day':'2023-03-01','duration_slots':4,'power_w':3500,'budget_g':2500,'first_slot':16,'last_slot':47}
    q=plan(raw,w,f,'same-time-yesterday')
    fitted=plan(raw,w,f,'fitted')
    out.mkdir()
    for n,v in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',q),('fitted-fixture-result',fitted)]:(out/(n+'.json')).write_bytes(enc(v))
    return e
def validated(w):
    fields(w,('schema','attribution','profile','method','snapshot_sha256','source_sha256'))
    if w['schema']!=MODEL or w['attribution']!=ATTR or w['method'] not in SCHEMES:raise ValueError('invalid model identity')
    pin(w['snapshot_sha256']);pin(w['source_sha256'])
    p=w['profile']
    if type(p) is not list or len(p)!=2 or any(type(q) is not list or len(q)!=48 or any(type(v) not in (int,float) or not 0<=v<=2000 for v in q) for q in p):
        raise ValueError('invalid model profile')
    return w
def plan(raw,w,q,method):
    validated(w);fields(q,('day','duration_slots','power_w','budget_g','first_slot','last_slot'))
    d=civil(q['day']);start,end,a,src=snapshot(raw)
    if src!=w['source_sha256'] or sha(raw)!=w['snapshot_sha256']:raise ValueError('model and snapshot pins differ')
    i=(d-start).days
    if not 7<=i<=len(a):raise ValueError('need seven complete historical days before the selected day')
    n,p,b,x,y=(q[k] for k in ('duration_slots','power_w','budget_g','first_slot','last_slot'))
    if any(type(t) is not int for t in (n,p,b,x,y)) or not 1<=n<=48 or not 1<=p<=10_000_000 or not 0<=b<=1_000_000_000 or not 0<=x<=y<48:
        raise ValueError('invalid workload request bounds')
    k=w['method'] if method=='fitted' else method
    if k not in SCHEMES+('same-time-yesterday','same-time-last-week'):raise ValueError('unknown forecast mode')
    estimates=predict(w['profile'],d,i,a[:i],k)
    windows=[(sum(estimates[j:j+n])*p,j) for j in range(x,y-n+2)]
    result={'day':d.isoformat(),'snapshot_sha256':w['snapshot_sha256'],'method':k,'energy_wh':p*n/2,
            'budget_g':b,'allowed_windows':len(windows),'forecast_only':True,'data_attribution':'Supported by National Energy SO Open Data'}
    if not windows:
        return {**result,'status':'no_window','choice':None}
    ng,j=min(windows); first=min(windows,key=lambda q:q[1])[0]
    # Integer products track 1/2000 gram (30min slot times watts times g/kWh).
    stamp=dt.datetime.combine(d,dt.time(),UTC)
    out={'start_utc':(stamp+j*SLOT).isoformat(),'end_utc':(stamp+(j+n)*SLOT).isoformat(),
         'forecast_grams':ng/2000,'earliest_grams':first/2000,'forecast_savings_g':(first-ng)/2000}
    if ng>b*2000:return {**result,'status':'budget_shortfall','choice':None,'minimum_candidate':out}
    return {**result,'status':'planned','choice':out}
def cli():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('project');a.add_argument('raw',type=Path)
    a=s.add_parser('train');a.add_argument('snapshot',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('plan');a.add_argument('snapshot',type=Path);a.add_argument('weights',type=Path);a.add_argument('request',type=Path);a.add_argument('--pin');a.add_argument('--method',choices=('same-time-yesterday','same-time-last-week','fitted'),default='same-time-yesterday')
    q=p.parse_args()
    try:
        code=0
        if q.cmd=='project':r=project(q.raw)
        elif q.cmd=='train':r=fit(load(q.snapshot),q.out)
        else:
            w=load(q.weights)
            if q.pin and sha(w)!=q.pin:raise ValueError('weights SHA-256 mismatch')
            r=plan(load(q.snapshot),json.loads(w),json.loads(load(q.request)),q.method)
            if r['status']!='planned':code=1
        sys.stdout.buffer.write(enc(r));return code
    except (ValueError,TypeError,KeyError,OSError,EOFError,OverflowError,csv.Error) as e:print(f'GramsShift: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(cli())
