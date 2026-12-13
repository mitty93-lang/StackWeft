"""SlumpTrace: inspect archived fresh-concrete laboratory flow records."""
import argparse,csv,io,json,math,re,sys
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
F=('cement','slag','fly_ash','water','superplasticizer','coarse_aggregate','fine_aggregate')
UNITS='kg/m3'
TEST=('slump_cm','flow_cm')
LIMIT=10*1024*1024
def inputs(vals):
    if not isinstance(vals,(tuple,list)) or len(vals)!=7 or not all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=3500 for v in vals):
        raise ValueError('seven nonnegative kg/m3 ingredient measurements required')
    if vals[3]==0 or sum(vals[:3])==0 or sum(vals[5:])==0:
        raise ValueError('water, binder and aggregates must each be present')
    return tuple(float(v) for v in vals)
def read(path):
    with open(path,'rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('file exceeds size limit')
    return b
def parse(text):
    d=csv.DictReader(io.StringIO(text))
    if tuple(d.fieldnames or ()) not in (('batch_id',)+F,('batch_id',)+F+TEST):
        raise ValueError('expected batch_id and the seven kg/m3 headers; measured slump_cm,flow_cm are optional as a pair')
    out=[];seen=set()
    for row in d:
        try:
            k=row.get('batch_id')
            if None in row or not isinstance(k,str) or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}',k) or k in seen:
                raise ValueError('invalid or repeated batch ID')
            xs=inputs([float(row[x]) for x in F]);y=None
            if 'flow_cm' in row:
                y=tuple(float(row[x]) for x in TEST)
                if not all(math.isfinite(v) and 0<=v<=300 for v in y):raise ValueError('invalid measured centimeters')
            seen.add(k);out.append((k,xs,y))
        except (ValueError,TypeError) as e:raise ValueError(f'line {d.line_num}: {e}') from e
        if len(out)>50000:raise ValueError('row limit exceeded')
    if not out:raise ValueError('missing batch rows')
    return out
def audit(rows):
    groups={};out=[]
    for k,x,y in rows:
        groups.setdefault(x,[]).append((k,y))
        binder=sum(x[:3])
        out.append({'batch_id':k,'total_kg_m3':round(sum(x),6),'binder_kg_m3':round(binder,6),
                    'water_to_binder':round(x[3]/binder,8),'measured_slump_cm':y[0] if y else None,'measured_flow_cm':y[1] if y else None})
    duplicates=[{'batch_ids':[k for k,_ in g],'distinct_flow_measurements':len({y[1] for _,y in g if y is not None})}
                for g in groups.values() if len(g)>1]
    return {'rows':out,'ingredient_units':UNITS,'equal_ingredient_groups':duplicates}
def feature(x,mode):
    if mode=='raw':return list(x)
    b=sum(x[:3]);a=sum(x[5:])
    if mode=='ratios':return [b,x[3]/b,x[4]/b,x[1]/b,x[2]/b,a,x[6]/a]
    if mode=='water':return [x[3]]
    raise ValueError('invalid feature mapping')
def validate(m):
    if not isinstance(m,dict) or m.get('schema')!='slumptrace.flow.v1' or tuple(m.get('ingredients',()))!=F:
        raise ValueError('invalid model schema')
    f=m.get('fit')
    if not isinstance(f,dict) or f.get('method') not in ('ridge','rbf') or f.get('feature_mode') not in ('raw','ratios'):
        raise ValueError('unsupported fitted method')
    def nums(a,n):return isinstance(a,list) and len(a)==n and all(type(v) in (int,float) and math.isfinite(v) and abs(v)<1e9 for v in a)
    if not all(nums(f.get(k),7) for k in ('mean','scale')) or min(f['scale'])<=0:
        raise ValueError('invalid transformations')
    if not all(nums(m.get(k),7) for k in ('minimum','maximum')) or any(a>b for a,b in zip(m['minimum'],m['maximum'])):
        raise ValueError('invalid audited training ranges')
    if not nums([f.get('offset')],1):raise ValueError('invalid offset')
    if f['method']=='ridge' and not nums(f.get('weights'),7):raise ValueError('invalid linear weights')
    if f['method']=='rbf':
        samples=f.get('anchors')
        if not isinstance(samples,list) or not 1<=len(samples)<=500 or not all(nums(z,7) for z in samples) or not nums(f.get('weights'),len(samples)) or not nums([f.get('gamma')],1) or f['gamma']<=0:raise ValueError('invalid kernel weights')
    if not nums(m.get('water_baseline'),2) or not nums([m.get('constant_baseline'),m.get('cv_residual_q80_cm')],2) or m['cv_residual_q80_cm']<0:
        raise ValueError('invalid evaluation metadata')
    return m
def kernel(a,b,g):return math.exp(-g*sum((x-y)**2 for x,y in zip(a,b)))
def estimate(f,ingredients):
    z=[(x-a)/b for x,a,b in zip(feature(ingredients,f['feature_mode']),f['mean'],f['scale'])]
    if f['method']=='ridge':return f['offset']+sum(w*x for w,x in zip(f['weights'],z))
    return f['offset']+sum(w*kernel(z,a,f['gamma']) for w,a in zip(f['weights'],f['anchors']))
def predict(m,ingredients):
    x=inputs(ingredients); outs=[k for k,v,a,b in zip(F,x,m['minimum'],m['maximum']) if not a<=v<=b]
    p=round(estimate(m['fit'],x),7)
    return {'flow_estimate_cm':None if outs else p,'outside_training_ingredients':outs,
            'cross_validation_absolute_error_q80_cm':m['cv_residual_q80_cm'],
            'water_only_baseline_cm':round(m['water_baseline'][0]+m['water_baseline'][1]*x[3],7)}
def review(m,rows):
    for k,x,y in rows:
        result=predict(m,x); candidate=result.pop('flow_estimate_cm')
        default=result['water_only_baseline_cm'] if 'water' not in result['outside_training_ingredients'] else None
        yield {'batch_id':k,'default_method':'water_only','default_flow_estimate_cm':default,
               'experimental_flow_estimate_cm':candidate,**result,'measured_flow_cm':None if y is None else y[1],
               'default_absolute_residual_cm':None if y is None or default is None else round(abs(default-y[1]),7),
               'experimental_absolute_residual_cm':None if y is None or candidate is None else round(abs(candidate-y[1]),7)}
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=p.add_subparsers(dest='command',required=True)
    for k in ('audit','review'):
        t=sub.add_parser(k);t.add_argument('csv')
    a=p.parse_args(argv)
    try:
        rows=parse(read(a.csv).decode('utf-8-sig'))
        if a.command=='audit':print(json.dumps(audit(rows),sort_keys=True))
        else:
            m=validate(json.loads(read(a.weights)))
            for q in review(m,rows):print(json.dumps(q,sort_keys=True))
        return 0
    except (ValueError,OSError) as e:
        print(str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
