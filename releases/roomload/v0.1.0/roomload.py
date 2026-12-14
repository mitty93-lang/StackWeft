"""RoomLoad: audit local hourly appliance-meter exports and review a bounded single-zone gap estimate."""
import argparse
import csv
from collections import defaultdict
from datetime import datetime
from hashlib import sha256
from io import BytesIO, TextIOWrapper
import json

from pathlib import Path
from statistics import median, mean
from zipfile import ZipFile

CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE='9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff'
ROOT=Path(__file__).resolve().parent
COLUMNS=('timestamp','whole_home_wh','kitchen_wh','laundry_wh','thermal_wh')
ISO='%Y-%m-%dT%H:00'
START_DEV='2009-07-01T00:00'
START_TEST='2010-01-01T00:00'
MODES=('clock','residual','joint')
CEILING=100_000

def unique_pairs(pairs):
    out={}
    for k,v in pairs:
        if k in out: raise ValueError('repeated JSON field: '+k)
        out[k]=v
    return out

def read(path):
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique_pairs)

def canonical(value):
    return (json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)+'\n').encode()

def write_new(path,obj):
    with Path(path).open('xb') as f: f.write(canonical(obj))

def file_hash(path):
    with Path(path).open('rb') as f: return sha256(f.read()).hexdigest()

def stamp(text):
    d=datetime.strptime(text,ISO)
    if d.strftime(ISO)!=text: raise ValueError('timestamp must be YYYY-MM-DDTHH:00')
    return d

def vector(row):
    if set(row)!=set(COLUMNS): raise ValueError('unexpected meter-header fields')
    d=stamp(row['timestamp'])
    values=[]
    for k in COLUMNS[1:]:
        raw=row[k]
        if raw is None or not isinstance(raw,str): raise ValueError('incomplete meter row')
        if raw=='': values.append(None);continue
        if not raw.isascii() or not raw.isdigit() or len(raw)>6 or int(raw)>CEILING:
            raise ValueError('invalid nonnegative integer watt-hours: '+k)
        values.append(int(raw))
    return d,tuple(values)

def source(path):
    if file_hash(path)!=SOURCE: raise ValueError('source SHA mismatch')
    groups=[];notes=defaultdict(int);block=None;prev=None;seen=set()
    def complete(h):
        if h is None: return
        dt,minutes,tot,k,l,t,bad=h
        notes['clock_hours']+=1
        if len(minutes)!=60 or bad: notes['incomplete_clock_hours']+=1;return
        whole=(tot+30)//60
        if k+l+t>whole: notes['inconsistent_complete_hours']+=1;return
        groups.append((dt,whole,k,l,t))
    with ZipFile(path) as archive:
        name='household_power_consumption.txt'
        with archive.open(name) as reader:
            f=TextIOWrapper(reader,encoding='ascii')
            header=tuple(f.readline().strip().split(';'))
            if header[0:3]!=('Date','Time','Global_active_power') or header[-3:]!=('Sub_metering_1','Sub_metering_2','Sub_metering_3'): raise ValueError('unexpected UCI columns')
            for line in f:
                dt,clock,power,_,_,_,k,l,t=line.rstrip('\r\n').split(';')
                notes['minute_records']+=1
                key=(dt,clock[:2])
                if prev!=key:
                    complete(block)
                    day,month,year=dt.split('/')
                    ts=f'{int(year):04d}-{int(month):02d}-{int(day):02d}T{clock[:2]}:00'
                    current=stamp(ts)
                    if current in seen or (block is not None and current<=block[0]): raise ValueError('input clock-order overlap')
                    seen.add(current);block=[current,set(),0,0,0,0,False];prev=key
                minute=clock[3:5]
                if minute in block[1] or len(clock)!=8 or clock[6:]!='00' or not minute.isdigit() or int(minute)>59:
                    block[6]=True
                block[1].add(minute)
                if any(x in ('','?') for x in (power,k,l,t)): block[6]=True;continue
                block[2]+=round(float(power)*1000);block[3]+=int(float(k));block[4]+=int(float(l));block[5]+=int(float(t))
            complete(block)
    return groups,dict(notes)

def profile_key(d):
    return f'{d.hour}:{int(d.weekday()>=5)}'

def keys(d,r):
    return f'{r//250}', f'{d.hour//6}:{r//250}'

def choose_value(values):
    return int(round(median(values)))

def fit(rows):
    by_clock=defaultdict(list); by_res=defaultdict(list);by_joint=defaultdict(list)
    for d,whole,k,l,t in rows:
        rem=whole-k-l;a,b=keys(d,rem)
        by_clock[profile_key(d)].append(t);by_res[a].append(t);by_joint[b].append(t)
    return {'schema':'roomload-hourly-residual-v1','source_sha':SOURCE,'creator':CREATOR,
            'clock':{k:choose_value(v) for k,v in by_clock.items()},
            'residual':{k:choose_value(v) for k,v in by_res.items() if len(v)>=18},
            'joint':{k:choose_value(v) for k,v in by_joint.items() if len(v)>=18},
            'supported_residual_wh':[min(w-k-l for _,w,k,l,_ in rows),max(w-k-l for _,w,k,l,_ in rows)]}

def estimate(model,d,rem,mode=None):
    mode=mode or model['selected']
    if mode not in MODES: raise ValueError('unknown estimator')
    a,b=keys(d,rem)
    if mode=='joint' and b in model['joint']: ans=model['joint'][b]
    elif mode in ('joint','residual') and a in model['residual']: ans=model['residual'][a]
    else: ans=model['clock'][profile_key(d)]
    return min(rem,max(0,ans))

def metrics(model,rows):
    preds={}
    for mode in MODES:
        err=[abs(estimate(model,d,w-k-l,mode)-t) for d,w,k,l,t in rows]
        preds[mode]={'eligible_hours':len(rows),'mae_wh':round(mean(err),8)}
    baseline=[abs((w-k-l)-t) for _,w,k,l,t in rows]
    preds['all_residual']={'eligible_hours':len(rows),'mae_wh':round(mean(baseline),8)}
    return preds

def audit(path,model):
    if model.get('schema')!='roomload-hourly-residual-v1' or model.get('source_sha')!=SOURCE:
        raise ValueError('unrecognized trained model')
    raw=Path(path).read_bytes()
    if len(raw)>10_000_000: raise ValueError('input exceeds 10 MB')
    reader=csv.DictReader(TextIOWrapper(BytesIO(raw),encoding='utf-8',newline=''))
    if tuple(reader.fieldnames or ())!=COLUMNS: raise ValueError('expected exact hourly meter CSV header')
    records=[];counts=defaultdict(int,omitted_hours=0);sums=defaultdict(int); prev=None
    for row in reader:
        d,(w,k,l,t)=vector(row)
        if prev is not None and d<=prev: raise ValueError('timestamps must be unique and chronological')
        if prev is not None:
            counts['omitted_hours']+=max(0,int((d-prev).total_seconds()//3600)-1)
        prev=d
        rec={'timestamp':row['timestamp'],'thermal_measured_wh':t,'thermal_estimated_wh':None,'unallocated_wh':None}
        if None in (w,k,l):
            state='insufficient_inputs'
        else:
            rem=w-k-l
            if rem<0 or (t is not None and t>rem):
                state='inconsistent_meter_balance'
            elif t is not None:
                state='measured';rec['unallocated_wh']=rem-t;sums['accepted_measured_wh']+=t
            elif not model['supported_residual_wh'][0]<=rem<=model['supported_residual_wh'][1]:
                state='outside_training_residual'
            else:
                state='estimate_review';guess=estimate(model,d,rem);rec['thermal_estimated_wh']=guess
                rec['unallocated_wh']=rem-guess;sums['provisional_estimated_wh']+=guess
        rec['status']=state;counts[state]+=1;records.append(rec)
    if not records: raise ValueError('CSV has no data')
    return {'schema':'roomload-meter-receipt-v1','input_sha256':sha256(raw).hexdigest(),'weights_sha256':sha256(canonical(model)).hexdigest(),
            'counts':dict(counts),'energy_wh':dict(sums),'rows':records}

def train(path,out):
    rows,notes=source(path)
    tr=[x for x in rows if x[0].strftime(ISO)<START_DEV]
    dv=[x for x in rows if START_DEV<=x[0].strftime(ISO)<START_TEST]
    te=[x for x in rows if x[0].strftime(ISO)>=START_TEST]
    validation=metrics(fit(tr),dv)
    mode=min(MODES,key=lambda m:(validation[m]['mae_wh'],MODES.index(m)))
    weight=dict(fit(tr+dv),selected=mode)
    supported=[r for r in te if weight['supported_residual_wh'][0]<=r[1]-r[2]-r[3]<=weight['supported_residual_wh'][1]]
    test=metrics(weight,supported)
    ev={'source':notes,'source_sha256':SOURCE,'fit_hours':len(tr),'dev_hours':len(dv),'holdout_hours':len(te),'eligible_holdout_hours':len(supported),
        'out_of_support_hours':len(te)-len(supported),'selected_on_dev':mode,'validation':validation,'test':test,
        'holdout_sha256':sha256(('\n'.join(d.strftime(ISO) for d,*_ in supported)+'\n').encode()).hexdigest()}
    out=Path(out);out.mkdir()
    write_new(out/'weights.json',weight);write_new(out/'evaluation.json',ev)
    # A small public measured fixture with the third zone intentionally withheld on alternating hours.
    # Raw or identity-bearing metadata is not copied, and the unchanged measurement timestamps are retained.
    with (out/'example.csv').open('x',encoding='utf-8',newline='') as f:
        c=csv.writer(f,lineterminator='\n');c.writerow(COLUMNS)
        for i,(d,w,k,l,t) in enumerate(supported[:8]): c.writerow((d.strftime(ISO),w,k,l,t if i%2==0 else ''))
    write_new(out/'example-result.json',audit(out/'example.csv',weight))

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('audit');a.add_argument('hourly_csv');a.add_argument('--weights',default=ROOT/'verified-run/weights.json');a.add_argument('--export')
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    a=p.parse_args()
    try:
        if a.cmd=='train': train(a.source,a.out);return
        result=audit(a.hourly_csv,read(a.weights))
        if a.export: write_new(a.export,result)
        print(canonical(result).decode(),end='')
    except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,'roomload: '+str(e)+'\n')

if __name__=='__main__': main()
