"""PostScope: offline campaign plan evidence and outcome reconciliation."""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
from io import TextIOWrapper
import json
import math
from pathlib import Path
import re
from statistics import mean, median
from zipfile import ZipFile

OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE='48e4739b4acbbcca8f03cbcfe145d82c2e665cdd5bb9e20618690d454ce93fd3'
HERE=Path(__file__).resolve().parent
TYPES=('Link','Photo','Status','Video')
FIELDS=('format','category','weekday','hour')
SAFE_ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')

def stable(o):return (json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def digest(o):return hashlib.sha256(stable(o)).hexdigest()
def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON entry: '+k)
        d[k]=v
    return d

def read(p):
    with Path(p).open('rb') as f:raw=f.read(2_000_001)
    if len(raw)>2_000_000:raise ValueError('JSON exceeds 2 MB')
    return json.loads(raw,object_pairs_hook=strict)

def write(p,o):
    with Path(p).open('xb') as f:f.write(stable(o))

def check_features(d):
    if type(d) is not dict or set(d)!=set(FIELDS):raise ValueError('expected exact format/category/weekday/hour fields')
    f,c,w,h=(d[k] for k in FIELDS)
    if type(f) is not str or f not in TYPES:raise ValueError('unrecognized format')
    for x,a,b in [(c,1,3),(w,1,7),(h,0,23)]:
        if type(x) is not int or not a<=x<=b:raise ValueError('invalid category, weekday or hour')
    return f,c,w,h

def source(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE:raise ValueError('source SHA-256 differs')
    subset=[]
    with ZipFile(path) as z:
        with z.open('dataset_Facebook.csv') as data:
            reader=csv.DictReader(TextIOWrapper(data,encoding='utf-8-sig'),delimiter=';')
            for i,row in enumerate(reader):
                x=dict(zip(FIELDS,(row['Type'],int(row['Category']),int(row['Post Weekday']),int(row['Post Hour']))))
                check_features(x)
                month=int(row['Post Month']); y=int(row['Total Interactions'])
                if not (1<=month<=12 and y>=0):raise ValueError('invalid archive month or response')
                subset.append((month,i,x,y))
    if len(subset)!=500:raise ValueError('unexpected source row count')
    return subset

def seen_group(x):
    f,c,w,h=check_features(x)
    return f'{f}:{c}'

def symbols(x):
    f,c,w,h=check_features(x)
    return ('type='+f,'category='+str(c),'weekday='+str(w),'block='+str(h//6),'typecat='+f+':'+str(c))

def fitted(rows,scheme):
    target=[y for _,_,_,y in rows]
    global_median=float(median(target))
    support=Counter(seen_group(x) for _,_,x,_ in rows)
    if scheme=='overall':
        return {'scheme':scheme,'global_median':global_median,'groups':dict(support)}
    cells=defaultdict(list)
    if scheme in ('format','categorical'):
        for _,_,x,y in rows:
            keys=symbols(x)
            for k in keys:cells[k].append(y)
        coeff={k:round((median(ys)-global_median)*len(ys)/(len(ys)+14),8) for k,ys in cells.items()}
        return {'scheme':scheme,'global_median':global_median,'groups':dict(support),'effects':coeff}
    # Penalized least squares on log(1+interaction count), coordinate updates in stable sorted order.
    tokens=[symbols(x) for _,_,x,_ in rows]
    ordkeys=sorted({k for r in tokens for k in r})
    where={k:[i for i,r in enumerate(tokens) if k in r] for k in ordkeys}
    log=[math.log1p(y) for y in target]; bias=mean(log); error=[v-bias for v in log]
    penalty=int(scheme.removeprefix('logridge-')); b={k:0.0 for k in ordkeys}
    for _ in range(55):
        step=mean(error);bias+=step;error=[v-step for v in error]
        for k,idx in where.items():
            kk=len(idx)
            step=(sum(error[j] for j in idx)-penalty*b[k])/(kk+penalty)
            b[k]+=step
            for j in idx:error[j]-=step
    return {'scheme':scheme,'global_median':global_median,'groups':dict(support),
            'intercept':round(bias,12),'effects':{k:round(v,12) for k,v in b.items()}}

def vertex(model,x):
    sym=symbols(x); kind=model['scheme']; b=model['global_median']
    if kind=='overall':return int(round(b))
    if kind=='format':
        value=b+model['effects'].get(sym[0],0)
    elif kind=='categorical':
        e=model['effects']
        value=b+e.get(sym[0],0)*.7+e.get(sym[1],0)*.6+e.get(sym[2],0)*.25+e.get(sym[3],0)*.4+e.get(sym[4],0)*.65
    else:
        value=math.expm1(model['intercept']+sum(model['effects'].get(k,0) for k in sym))
    return max(0,int(round(value)))

def error(model,rows):
    v=[abs(vertex(model,x)-y) for _,_,x,y in rows]
    return round(mean(v),8)

def validate_model(w):
    if type(w) is not dict or w.get('schema')!='postscope-campaign-v1' or w.get('source_sha256')!=SOURCE or w.get('creator')!=OWNER:
        raise ValueError('unrecognized model')
    if w.get('scheme') not in ('overall','format','categorical','logridge-4','logridge-16','logridge-64'):
        raise ValueError('unrecognized model scheme')
    spread=w.get('development_abs_error_p80')
    if type(spread) is not int or not 0<=spread<=1_000_000_000:raise ValueError('invalid fit-band width')
    for name in ('global_median',)+ (('intercept',) if w['scheme'].startswith('logridge-') else ()):
        value=w[name]
        if type(value) not in (int,float) or not abs(value)<=1000000000:raise ValueError('invalid model coefficient')
    effect=w.get('effects',{})
    if type(effect) is not dict or len(effect)>100 or any(type(v) not in (int,float) or not abs(v)<=1e9 for v in effect.values()):
        raise ValueError('invalid model coefficients')
    if type(w.get('groups')) is not dict or len(w['groups'])>12 or any(type(v) is not int or not 0<=v<=500 for v in w['groups'].values()):
        raise ValueError('invalid group support')
    return w

def validate_request(plan):
    if type(plan) is not dict or set(plan)!= {'drafts'} or type(plan['drafts']) is not list or not 1<=len(plan['drafts'])<=1000:
        raise ValueError('plan must contain one to 1,000 drafts')
    names=set()
    for x in plan['drafts']:
        if type(x) is not dict or set(x)!= {'draft_id','features'}: raise ValueError('unrecognized draft fields')
        n=x['draft_id']
        if type(n) is not str or not SAFE_ID.fullmatch(n) or n in names:raise ValueError('invalid or duplicate draft ID')
        names.add(n);check_features(x['features'])
    return plan

def review(plan,model):
    validate_request(plan);validate_model(model)
    values=[]
    width=model['development_abs_error_p80']
    for row in plan['drafts']:
        x=row['features'];g=seen_group(x);support=model['groups'].get(g,0); key=row['draft_id']
        estimate=vertex(model,x) if support>=6 else None
        values.append({'draft_id':key,'historical_group_rows':support,'interaction_estimate':estimate,
                      'historical_median_comparator':None if estimate is None else int(round(model['global_median'])),
                      'development_error_band':None if estimate is None else [max(0,estimate-width),estimate+width],
                      'status':'model_review' if estimate is not None else 'insufficient_group_support'})
    return {'schema':'postscope-draft-review-v1','drafts_sha256':digest(plan),'model_sha256':digest(model),'rows':values}

def reconcile(plan,model,reported,outcomes):
    if review(plan,model)!=reported:raise ValueError('review no longer matches plan and model')
    known={r['draft_id']: r for r in reported['rows']}
    if type(outcomes) is not dict or not outcomes or not set(outcomes)<=set(known):raise ValueError('outcomes must map known draft IDs only')
    rows=[]
    for name,y in sorted(outcomes.items()):
        if type(y) is not int or not 0<=y<=1_000_000_000:raise ValueError('invalid observed interactions')
        estimate=known[name]['interaction_estimate']; baseline=known[name]['historical_median_comparator']
        rows.append({'draft_id':name,'observed_interactions':y,'archived_interaction_estimate':estimate,
                     'absolute_error':None if estimate is None else abs(estimate-y),
                     'historical_median_absolute_error':None if baseline is None else abs(baseline-y)})
    examples=[x['absolute_error'] for x in rows if x['absolute_error'] is not None]
    comparator=[x['historical_median_absolute_error'] for x in rows if x['historical_median_absolute_error'] is not None]
    return {'schema':'postscope-outcome-reconciliation-v1','review_sha256':digest(reported),'outcomes_sha256':digest(outcomes),
            'unreported_draft_ids':sorted(set(known)-set(outcomes)),'rows':rows,
            'observed_total':sum(outcomes.values()),'scored_outcomes':len(examples),
            'outcome_mae':None if not examples else round(mean(examples),8),
            'historical_median_outcome_mae':None if not comparator else round(mean(comparator),8)}

def train(path,out):
    rows=source(path)
    fit=[q for q in rows if q[0]<=8];dev=[q for q in rows if 9<=q[0]<=10];test=[q for q in rows if q[0]>=11]
    schemes=('overall','format','categorical','logridge-4','logridge-16','logridge-64')
    options={key:fitted(fit,key) for key in schemes}
    choices={key:error(w,dev) for key,w in options.items()}
    chosen=min(schemes,key=lambda k:(choices[k],schemes.index(k)))
    model=options[chosen]
    dev_err=sorted(abs(vertex(model,x)-y) for _,_,x,y in dev if model['groups'].get(seen_group(x),0)>=6)
    w=dev_err[math.ceil(len(dev_err)*.8)-1]
    model.update(schema='postscope-campaign-v1',creator=OWNER,source_sha256=SOURCE,development_abs_error_p80=w)
    eligible=[q for q in test if model['groups'].get(seen_group(q[2]),0)>=6]
    raw=[abs(vertex(model,x)-y) for _,_,x,y in eligible]
    baseline={k:error(o,eligible) for k,o in options.items()}
    master={'source_sha256':SOURCE,'fitted_on_months':[1,8],'selected_on_months':[9,10],
            'holdout_months':[11,12],'splits':{'fit':len(fit),'development':len(dev),'holdout':len(test)},
            'development_mae':choices,'winner':chosen,'eligible_holdout':len(eligible),'eligible_development_for_band':len(dev_err),
            'held_out_mae':baseline,'holdout_sha256':digest([[m,i] for m,i,_,_ in test]),
            'development_abs_error_p80':w,'holdout_inside_development_band':sum(x<=w for x in raw)}
    example={'drafts':[{'draft_id':f'archive-row-{i:03d}','features':x} for _,i,x,y in test[:6]]}
    seen=review(example,model)
    results={f'archive-row-{i:03d}':y for _,i,x,y in test[:4]}
    rec=reconcile(example,model,seen,results)
    out=Path(out);out.mkdir()
    for label,value in [('weights',model),('evaluation',master),('example',example),('example-result',seen),
                        ('example-outcomes',results),('example-reconciliation',rec)]:write(out/(label+'.json'),value)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='action',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    v=s.add_parser('review');v.add_argument('plan');v.add_argument('--out');v.add_argument('--weights',default=HERE/'verified-run/weights.json')
    q=s.add_parser('reconcile');q.add_argument('plan');q.add_argument('review');q.add_argument('outcomes');q.add_argument('out');q.add_argument('--weights',default=HERE/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.action=='train':train(a.source,a.out);return
        plan=read(a.plan);model=read(a.weights)
        results=review(plan,model) if a.action=='review' else reconcile(plan,model,read(a.review),read(a.outcomes))
        if a.out:write(a.out,results)
        print(stable(results).decode(),end='')
    except (ValueError,TypeError,KeyError,OSError,OverflowError) as e:p.exit(2,'postscope: '+str(e)+'\n')

if __name__=='__main__':main()
