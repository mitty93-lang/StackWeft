"""FleetWindow: offline weather-to-capacity planning for hourly bicycle rentals."""
import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from datetime import datetime, date, timedelta
from pathlib import Path
from statistics import median, mean
from zipfile import ZipFile

AUTHOR = 'Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE = '139e9908f0a3544bb222386855c9ce107e96467306bb8e4ce936aab59e7baac4'
BASE = Path(__file__).resolve().parent
FIELDS = ('hour','weekend','holiday','temperature_c','humidity_pct','solar_mj_m2','rain_mm','snow_cm','open')
CUTS = {0:range(23),1:[0],2:[0],3:range(-10,32,3),4:range(15,91,10),5:[0,.04,.12,.4,1,2],6:[0,.25,1,3],7:[0,.5,2,4]}
TRAIN_END = '2018-07-01'
DEV_END = '2018-09-01'
SHASPACE = hashlib.sha256

def no_duplicates(items):
    out = {}
    for key, value in items:
        if key in out: raise ValueError('duplicate JSON field: '+key)
        out[key] = value
    return out

def read(path):
    return json.loads(Path(path).read_text(),object_pairs_hook=no_duplicates)

def save(path,obj):
    with Path(path).open('x',encoding='utf-8') as handle:
        handle.write(json.dumps(obj,ensure_ascii=False,indent=2,sort_keys=True,allow_nan=False)+'\n')

def features(row):
    if not isinstance(row,dict) or set(row)!=set(FIELDS): raise ValueError('expected exact hourly weather and calendar fields')
    if type(row['hour']) is not int or not 0 <= row['hour'] <= 23: raise ValueError('hour must be 0 to 23')
    for k in ('weekend','holiday','open'):
        if type(row[k]) is not bool: raise ValueError(k+' must be boolean')
    for k,lo,hi in zip(FIELDS[3:8],[-50,0,0,0,0],[60,100,10,200,100]):
        v=row[k]
        if type(v) not in (int,float) or not lo<=v<=hi: raise ValueError('invalid range: '+k)
    return tuple(row[k] for k in FIELDS)

def parse_source(path):
    raw=Path(path).read_bytes()
    if SHASPACE(raw).hexdigest()!=SOURCE: raise ValueError('source SHA mismatch')
    with ZipFile(io.BytesIO(raw)) as z:
        data=z.read('SeoulBikeData.csv').decode('cp1252')
    result=[]
    for r in list(csv.reader(io.StringIO(data)))[1:]:
        dt=datetime.strptime(r[0],'%d/%m/%Y').date()
        row=dict(zip(FIELDS,(int(r[2]),dt.weekday()>=5,r[12]=='Holiday',float(r[3]),float(r[4]),float(r[8]),float(r[9]),float(r[10]),r[13]=='Yes')))
        result.append((str(dt),row,int(r[1])))
        features(row)
    if len(result)!=8760 or any(r[1]['hour']!=i%24 for i,r in enumerate(result)): raise ValueError('invalid source sequence')
    return result

def fit(rows,n):
    vals=[(features(x),math.log1p(y),y) for _,x,y in rows if x['open']]
    cells=defaultdict(list)
    for x,_,y in vals: cells[str(x[0])+':'+str(int(x[1] or x[2]))].append(y)
    cal={k:float(median(y)) for k,y in cells.items()}
    # Explicit hour-dependent baseline plus learned residual splits, including time x rain/temperature.
    candidates=[]
    for field,cuts in CUTS.items():
        for cutoff in cuts:
            groups=[None] if field in (0,1,2) else [None,0,1,2,3]
            for g in groups:
                left=[];right=[]
                for idx,(x,_,_) in enumerate(vals):
                    if g is not None and x[0]//6!=g: continue
                    (left if x[field]<=cutoff else right).append(idx)
                if min(len(left),len(right))>=35: candidates.append((field,cutoff,g,left,right))
    residual=[log-math.log1p(cal[str(x[0])+':'+str(int(x[1] or x[2]))]) for x,log,_ in vals]
    stumps=[]
    for _ in range(n):
        best=None; gain=-1.
        for field,c,g,left,right in candidates:
            a=sum(residual[i] for i in left)/len(left); b=sum(residual[i] for i in right)/len(right)
            score=len(left)*a*a+len(right)*b*b
            if score>gain: gain=score; best=(field,c,g,left,right,a,b)
        field,c,g,l,r,a,b=best
        a=round(a*.23,12);b=round(b*.23,12)
        for i in l: residual[i]-=a
        for i in r: residual[i]-=b
        stumps.append([field,c,g,a,b])
    return {'attribution':AUTHOR,'archive_sha256':SOURCE,'schema':'fleetwindow-model-v1','calendar':cal,'stumps':stumps}

def forecast(model,row,calendar=False):
    x=features(row)
    if not x[-1]: return 0
    val=model['calendar'][str(x[0])+':'+str(int(x[1] or x[2]))]
    if calendar: return int(round(val))
    score=math.log1p(val)
    for i,c,g,a,b in model['stumps']:
        if g is None or x[0]//6==g: score += a if x[i]<=c else b
    return max(0,int(round(math.expm1(score))))

LIMITS={'per_unit':(1,1_000_000),'max_units_per_hour':(1,10),'budget_unit_hours':(0,240),
        'gap_cost':(1,10000),'unit_hour_cost':(0,1000000),'switch_cost':(0,1000000)}

def limits(cfg):
    if not isinstance(cfg,dict) or set(cfg)!=set(LIMITS): raise ValueError('expected exact capacity policy fields')
    for k,(lo,hi) in LIMITS.items():
        if type(cfg[k]) is not int or not lo<=cfg[k]<=hi: raise ValueError('invalid policy '+k)
    return cfg

def optimize(demand,opens,cfg):
    cfg=limits(cfg)
    if len(demand)!=len(opens) or not 1<=len(demand)<=24: raise ValueError('invalid planning horizon length')
    if any(type(x) is not int or x<0 for x in demand) or any(type(x) is not bool for x in opens):
        raise ValueError('invalid demand or service hours')
    per=cfg['per_unit']; maxu=cfg['max_units_per_hour']; budget=cfg['budget_unit_hours']
    gap=cfg['gap_cost']; cost=cfg['unit_hour_cost']; sw=cfg['switch_cost']
    states={(0,0):(0,())}
    for expected,active in zip(demand,opens):
        nxt={}
        for (prior,spent),(value,path) in states.items():
            for level in range(1+min(maxu if active else 0,budget-spent)):
                key=(level,spent+level)
                val=(value+max(0,expected-level*per)*gap+cost*level+sw*abs(prior-level),path+(level,))
                if key not in nxt or val<nxt[key]: nxt[key]=val
        states=nxt
    objective,units=min((v+sw*end,p) for (end,_),(v,p) in states.items())
    return {'objective':objective,'planned_units':list(units),'unit_hours':sum(units),
            'uncovered_proxy':sum(max(0,y-u*per) for y,u in zip(demand,units))}

def plan(model,doc,calendar=False):
    if not isinstance(doc,dict) or set(doc)!= {'date','hours','policy'}: raise ValueError('expected date, hours and policy')
    day=date.fromisoformat(doc['date'])
    hourly=doc['hours']
    if not isinstance(hourly,list) or len(hourly)!=24: raise ValueError('one complete 24-hour day required')
    for i,row in enumerate(hourly):
        features(row)
        if row['hour']!=i or row['weekend']!=(day.weekday()>=5): raise ValueError('unordered hour or calendar mismatch')
    if len({x['holiday'] for x in hourly})!=1: raise ValueError('holiday must be consistent across day')
    demand=[forecast(model,r,calendar) for r in hourly]
    mult=100 if calendar else model.get('planning_percentage',100)
    design=[(r*mult+99)//100 for r in demand]
    result=optimize(design,[r['open'] for r in hourly],doc['policy'])
    result.update(date=str(day),projection='calendar' if calendar else 'weather',forecast=demand,planning_load=design,policy=doc['policy'])
    return result

POLICY={'per_unit':250,'max_units_per_hour':6,'budget_unit_hours':52,'gap_cost':3,'unit_hour_cost':70,'switch_cost':20}

def metrics(rows,model):
    values={}
    for k,cal in [('weather',False),('calendar',True)]:
        pairs=[(forecast(model,r,cal),y) for _,r,y in rows if r['open']]
        values[k]={'open_mae':round(mean(abs(a-b) for a,b in pairs),8),'open_hours':len(pairs)}
    return values

def train(path,out):
    rows=parse_source(path)
    train=[r for r in rows if r[0]<TRAIN_END]; dev=[r for r in rows if TRAIN_END<=r[0]<DEV_END]; test=[r for r in rows if DEV_END<=r[0]]
    full=fit(train,56); dev_mae={}
    for n in (8,20,36,56):
        sub=dict(full,stumps=full['stumps'][:n]);dev_mae[str(n)]=metrics(dev,sub)['weather']['open_mae']
    chosen=min((dev_mae[str(n)],n) for n in (8,20,36,56))[1]
    def backtest(data,model,calendar):
        uncovered=units=proj_cost=switches=0
        for i in range(0,len(data),24):
            day=data[i:i+24]; doc={'date':day[0][0],'hours':[r for _,r,_ in day],'policy':POLICY}
            result=plan(model,doc,calendar)
            schedule=result['planned_units']
            uncovered+=sum(max(0,y-u*POLICY['per_unit']) for (_,_,y),u in zip(day,schedule))
            switches+=sum(abs(a-b) for a,b in zip([0]+schedule,schedule+[0]))
            units+=result['unit_hours'];proj_cost+=result['objective']
        actual=POLICY['gap_cost']*uncovered+POLICY['unit_hour_cost']*units+POLICY['switch_cost']*switches
        return {'uncovered_proxy':uncovered,'unit_hours':units,'planned_objective':proj_cost,
                'observed_objective':actual,'switch_units':switches}
    provisional=dict(full,stumps=full['stumps'][:chosen])
    dev_policies={str(n):backtest(dev,dict(provisional,planning_percentage=n),False) for n in (75,100,115,130,150)}
    percentage=min((m['observed_objective'],int(n)) for n,m in dev_policies.items())[1]
    dev_calendar=backtest(dev,provisional,True)
    model=dict(fit(train+dev,chosen),planning_percentage=percentage,
               advisory_default='calendar' if dev_calendar['observed_objective']<dev_policies[str(percentage)]['observed_objective'] else 'weather')
    day_hash=SHASPACE(('\n'.join(f"{d}T{x['hour']:02d}" for d,x,_ in test)+'\n').encode()).hexdigest()
    evaluation={'source_sha256':SOURCE,'fit_hours':len(train),'dev_hours':len(dev),'test_hours':len(test),'test_split_sha256':day_hash,
                 'dev_mae_by_rounds':dev_mae,'selected_rounds':chosen,'selection_on_dev_only':True,
                 'held_out':metrics(test,model),'policy_assumptions':POLICY,
                 'train_end_exclusive':TRAIN_END,'dev_end_exclusive':DEV_END,'dev_policies':dev_policies,
                 'dev_calendar_policy':dev_calendar,'planning_percentage':percentage,'advisory_default':model['advisory_default'],
                 'realized_proxy':{k:backtest(test,model,k=='calendar') for k in ('weather','calendar')}}
    day=test[:24]; example={'date':day[0][0],'hours':[x for _,x,_ in day],'policy':POLICY}
    out=Path(out)
    out.mkdir(parents=True,exist_ok=False)
    for name,value in [('weights',model),('evaluation',evaluation),('example',example),('example-result',plan(model,example)),('example-calendar',plan(model,example,True))]:
        save(out/(name+'.json'),value)

def main():
    p=argparse.ArgumentParser(description=__doc__); s=p.add_subparsers(dest='cmd',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    f=s.add_parser('plan');f.add_argument('day');f.add_argument('--weights',default=BASE/'verified-run/weights.json');f.add_argument('--calendar',action='store_true');f.add_argument('--export')
    c=s.add_parser('compare');c.add_argument('day');c.add_argument('--weights',default=BASE/'verified-run/weights.json')
    args=p.parse_args()
    try:
        if args.cmd=='train': train(args.source,args.out);return
        model=read(args.weights)
        if model.get('schema')!='fleetwindow-model-v1' or model.get('archive_sha256')!=SOURCE: raise ValueError('unexpected model profile')
        day=read(args.day)
        result=plan(model,day,args.calendar) if args.cmd=='plan' else {k:plan(model,day,k=='calendar') for k in ('weather','calendar')}
        if getattr(args,'export',None): save(args.export,result)
        print(json.dumps(result,sort_keys=True,allow_nan=False))
    except (OSError,ValueError,KeyError,TypeError) as e: p.exit(2,'fleetwindow: '+str(e)+'\n')

if __name__=='__main__': main()
