"""RainWindow: check dated station observations and estimate next-day measurable precipitation."""
import argparse,csv,datetime as dt,io,json,math,re,sys
from pathlib import Path
from collections import deque
HEADER=('date','tmin_tenth_c','tmax_tenth_c','precip_tenth_mm')
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
LIMIT=16*1024*1024
F=('sin_year','cos_year','temperature_mean','temperature_range','temperature_change','wet_today','wet_two_days','log_precip_today','log_precip_three_days','mean_range_three_days')
def bounded(path):
    with open(path,'rb') as f: data=f.read(LIMIT+1)
    if len(data)>LIMIT:raise ValueError('input too large')
    return data
def parse(text):
    reader=csv.DictReader(io.StringIO(text))
    if tuple(reader.fieldnames or ())!=HEADER:raise ValueError('expected header: '+','.join(HEADER))
    out=[]
    for row in reader:
        n=reader.line_num
        if None in row or any(type(row.get(k)) is not str for k in HEADER):raise ValueError(f'malformed row {n}')
        day,*rest=[row[k] for k in HEADER]
        if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}',day):raise ValueError(f'invalid ISO date on row {n}')
        d=dt.date.fromisoformat(day)
        if out and d<=out[-1][0]:raise ValueError(f'duplicate or out-of-order date on row {n}')
        if any(not re.fullmatch(r'-?[0-9]{1,5}',v) for v in rest):raise ValueError(f'invalid integer observation on row {n}')
        low,high,p=map(int,rest)
        if not -900<=low<=high<=650 or not 0<=p<=15000:raise ValueError(f'observation outside supported ranges on row {n}')
        out.append((d,low,high,p))
        if len(out)>100000:raise ValueError('too many observations')
    if not out:raise ValueError('missing data rows')
    return out
def audit(rows):
    gaps=[]
    for a,b in zip(rows,rows[1:]):
        gap=(b[0]-a[0]).days-1
        if gap:gaps.append({'after':a[0].isoformat(),'before':b[0].isoformat(),'missing_days':gap})
    return {'first':rows[0][0].isoformat(),'last':rows[-1][0].isoformat(),'observations':len(rows),'missing_days':sum(g['missing_days'] for g in gaps),'gaps':gaps,'measurable_days':sum(r[3]>0 for r in rows)}
def consecutive(rows):
    return all((b[0]-a[0]).days==1 for a,b in zip(rows,rows[1:]))
def vector(window):
    a,b,c=window
    phi=math.tau*(c[0].timetuple().tm_yday-1)/365.2425
    return [math.sin(phi),math.cos(phi),(c[1]+c[2])/20,(c[2]-c[1])/10,
            (c[1]+c[2]-b[1]-b[2])/20,int(c[3]>0),int(a[3]>0)+int(b[3]>0),
            math.log1p(c[3]/10),math.log1p(sum(r[3] for r in window)/10),
            sum(r[2]-r[1] for r in window)/30]
def sigmoid(x):
    return 1/(1+math.exp(-max(-50,min(50,x))))
def validated(m):
    if not isinstance(m,dict) or m.get('schema')!='rainwindow.daily.v1' or tuple(m.get('features',()))!=F:raise ValueError('invalid model schema or feature order')
    def listnum(a,n):return isinstance(a,list) and len(a)==n and all(type(x) in (float,int) and math.isfinite(x) and abs(x)<1e6 for x in a)
    if not all(listnum(m.get(k),len(F)) for k in ('mean','scale','coef')) or min(m['scale'])<=0 or not listnum([m.get('offset')],1):
        raise ValueError('invalid model vectors')
    for k,n in [('month',12),('month_persistence',24)]:
        if not listnum(m.get(k),n) or any(x<0 or x>1 for x in m[k]):raise ValueError('invalid baseline probability table')
    return m
def probabilities(m,row,day):
    x=vector(row);wet=int(row[-1][3]>0)
    idx=day.month-1
    pred=sigmoid(m['offset']+sum(w*(v-c)/d for w,v,c,d in zip(m['coef'],x,m['mean'],m['scale'])))
    return {'model':round(pred,10),'climatology':m['month'][idx],'seasonal_persistence':m['month_persistence'][2*idx+wet]}
def predict(m,rows):
    if len(rows)<3 or not consecutive(rows[-3:]):raise ValueError('requires three consecutive latest observations; gaps are not filled')
    end=rows[-1][0]
    if end.year>=9999:raise ValueError('last date outside the supported forecast range')
    target=end+dt.timedelta(days=1)
    return {'observation_through':end.isoformat(),'target_day':target.isoformat(),'threshold_mm':0.1,
            'probability_by_method':probabilities(m,rows[-3:],target)}
def backtest(m,rows):
    win=deque(maxlen=4)
    for r in rows:
        win.append(r)
        current=list(win)
        if len(current)!=4 or not consecutive(current):continue
        previous=current[:3]
        yield {'day':r[0].isoformat(),'observed':int(r[3]>0),'probability_by_method':probabilities(m,previous,r[0])}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=p.add_subparsers(dest='command',required=True)
    for name in ('audit','estimate','walk'):
        q=sub.add_parser(name);q.add_argument('input')
    args=p.parse_args(argv)
    try:
        r=parse(bounded(args.input).decode('utf-8-sig'))
        if args.command=='audit': print(json.dumps(audit(r),sort_keys=True))
        else:
            m=validated(json.loads(bounded(args.weights)))
            if args.command=='estimate': print(json.dumps(predict(m,r),sort_keys=True))
            else:
                for row in backtest(m,r):print(json.dumps(row,sort_keys=True))
        return 0
    except (ValueError,OSError) as e:
        print(str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
