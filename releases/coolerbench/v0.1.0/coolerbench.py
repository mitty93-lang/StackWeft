"""CoolerBench: inspect archived hydraulic temperature-cycle exports."""
import argparse,csv,io,json,math,re,statistics,sys
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
CLASSES=(3,20,100)
NAME={3:'lowest cooler-efficiency test condition',20:'reduced cooler-efficiency test condition',100:'full cooler-efficiency test condition'}
CHAN=('ts1_c','ts2_c','ts3_c','ts4_c')
FIELDS=('cycle_id','sample')+CHAN
FEATS=tuple(f'{k}_{f}' for f in ('mean','range','late_minus_early') for k in CHAN)+('mean_ts2_minus_ts1','mean_ts3_minus_ts4')
LIMIT=20*1024*1024
def read(path):
    with open(path,'rb') as f:b=f.read(LIMIT+1)
    if len(b)>LIMIT:raise ValueError('file exceeds size limit')
    return b
def one(z):
    if not isinstance(z,(tuple,list)) or len(z)!=4 or not all(isinstance(c,(tuple,list)) and len(c)==60 and all(type(x) in (int,float) and math.isfinite(x) and -100<=x<=350 for x in c) for c in z):
        raise ValueError('expected four channels of 60 finite Celsius observations')
    return z
def parse(text):
    csvrows=csv.DictReader(io.StringIO(text))
    if tuple(csvrows.fieldnames or ())!=FIELDS:raise ValueError('expected cycle_id,sample,ts1_c,ts2_c,ts3_c,ts4_c')
    groups={}
    for row in csvrows:
        g=row.get('cycle_id');t=row.get('sample')
        if None in row or type(g) is not str or not re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}',g) or type(t) is not str or not re.fullmatch(r'[0-9]{1,2}',t):
            raise ValueError(f'invalid record on line {csvrows.line_num}')
        t=int(t);q=groups.setdefault(g,{})
        if not 0<=t<60 or t in q:raise ValueError(f'invalid or duplicated sample in {g}')
        try:v=[float(row[k]) for k in CHAN]
        except (ValueError,TypeError) as exc:raise ValueError(f'malformed temperature on line {csvrows.line_num}') from exc
        if not all(math.isfinite(x) and -100<=x<=350 for x in v):raise ValueError(f'nonfinite or unsupported Celsius value on line {csvrows.line_num}')
        q[t]=v
        if len(groups)>3000:raise ValueError('file contains more than 3000 cycles')
    if not groups:raise ValueError('no cycles')
    return groups
def materialize(group):
    return one([[group[t][i] for t in range(60)] for i in range(4)])
def quality(groups):
    out=[]
    for ident,g in groups.items():
        missed=[t for t in range(60) if t not in g]
        data={'cycle_id':ident,'samples':len(g),'expected_samples':60,'missing_samples':missed}
        if not missed:
            z=materialize(g)
            data['sensor_summary']={k:{'mean_c':round(statistics.fmean(c),6),'min_c':min(c),'max_c':max(c)} for k,c in zip(CHAN,z)}
        out.append(data)
    return out
def feature(z):
    z=one(z);mean=[statistics.fmean(c) for c in z]
    return mean+[max(c)-min(c) for c in z]+[statistics.fmean(c[-12:])-statistics.fmean(c[:12]) for c in z]+[mean[1]-mean[0],mean[2]-mean[3]]
def validate(m):
    if not isinstance(m,dict) or m.get('schema')!='coolerbench.qda.v1' or tuple(m.get('features',()))!=FEATS or tuple(m.get('labels',()))!=CLASSES:
        raise ValueError('unsupported model schema')
    num=lambda a,n:isinstance(a,list) and len(a)==n and all(type(x) in (float,int) and math.isfinite(x) and abs(x)<1e7 for x in a)
    for k in ('mean','scale','lower','upper'):
        if not num(m.get(k),len(FEATS)):raise ValueError('invalid feature scaling')
    if min(m['scale'])<=0 or any(a>b for a,b in zip(m['lower'],m['upper'])):
        raise ValueError('invalid training support')
    p=m.get('params')
    if not isinstance(p,list) or len(p)!=3 or not all(isinstance(a,dict) and num(a.get('mean'),len(FEATS)) and num([a.get('log_prior')],1) and isinstance(a.get('chol'),list) and len(a['chol'])==len(FEATS) and all(num(c,i+1) and c[-1]>0 for i,c in enumerate(a['chol'])) for a in p):
        raise ValueError('invalid covariance parameters')
    if not num(m.get('baseline'),3) or not num([m.get('score_share_threshold')],1) or not .33<=m['score_share_threshold']<=1:
        raise ValueError('invalid scoring settings')
    return m
def classify(m, vec):
    z=[(a-b)/c for a,b,c in zip(vec,m['mean'],m['scale'])]
    scores=[]
    for x in m['params']:
        d=[v-a for v,a in zip(z,x['mean'])];w=[]
        for i,row in enumerate(x['chol']):
            w.append((d[i]-sum(a*b for a,b in zip(w,row[:-1])))/row[-1])
        scores.append(x['log_prior']-.5*sum(y*y for y in w)-sum(math.log(row[-1]) for row in x['chol']))
    ix=max(range(3),key=lambda i:(scores[i],-i));share=1/sum(math.exp(max(-50,(v-scores[ix])/2)) for v in scores)
    reference=min(range(3),key=lambda i:(abs(vec[1]-m['baseline'][i]),i))
    oor=[k for k,v,lo,hi,scale in zip(FEATS,vec,m['lower'],m['upper'],m['scale']) if v<lo-.25*scale or v>hi+.25*scale]
    reasons=(['outside_training_support'] if oor else [])+(['weak_class_separation'] if share<m['score_share_threshold'] else [])
    return {'suggested_condition':CLASSES[ix],'accepted_condition':None if reasons else CLASSES[ix],
            'description':NAME[CLASSES[ix]],'review_reasons':reasons,'outside_features':oor,'score_share':round(share,8),
            'baseline_condition':CLASSES[reference]}
def review(m,groups):
    out=[]
    for ident,g in groups.items():
        missing=[t for t in range(60) if t not in g]
        if missing:
            out.append({'cycle_id':ident,'default_condition':None,'experimental_accepted_condition':None,'review_reasons':['incomplete_cycle'],'missing_samples':missing})
        else:
            vec=feature(materialize(g))
            r=classify(m,vec)
            reference=r.pop('baseline_condition')
            outside=vec[1]<m['lower'][1]-.25*m['scale'][1] or vec[1]>m['upper'][1]+.25*m['scale'][1]
            out.append({'cycle_id':ident,'default_method':'mean_ts2_nearest_centroid',
                        'default_condition':None if outside else reference,
                        'default_review_reasons':['outside_ts2_training_support'] if outside else [],
                        'experimental_suggested_condition':r.pop('suggested_condition'),
                        'experimental_accepted_condition':r.pop('accepted_condition'),
                        'experimental_description':r.pop('description'),
                        **r})
    return out

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=p.add_subparsers(dest='command',required=True)
    for k in ('audit','review'):sub.add_parser(k).add_argument('csv')
    a=p.parse_args(argv)
    try:
        g=parse(read(a.csv).decode('utf-8-sig'))
        out=quality(g) if a.command=='audit' else review(validate(json.loads(read(a.weights))),g)
        for q in out:print(json.dumps(q,sort_keys=True))
        return 0
    except (ValueError,OSError) as e:print(str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
