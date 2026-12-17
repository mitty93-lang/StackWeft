"""TransitBench: reproduce and inspect archived Kepler candidate triage."""
import argparse,csv,hashlib,json,math,re,sys
from collections import Counter
from pathlib import Path
from statistics import mean
OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='39594ef046e93c7a8f8a046077ec0a42ec5207d92642ad33bf76ce69bfbd110b'
ROOT=Path(__file__).resolve().parent
FEATURES=('koi_period','koi_depth','koi_duration','koi_prad','koi_model_snr','koi_steff','koi_slogg')
IDS=('kepid','kepoi_name')
def pack(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(pack(x)).hexdigest()
def once(p,x):
    with Path(p).open('xb') as f:f.write(pack(x))
def hook(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def read(p):
    with Path(p).open('rb') as f:b=f.read(5_000_001)
    if len(b)>5_000_000:raise ValueError('JSON exceeds 5 MB')
    return json.loads(b,object_pairs_hook=hook)
def features(row):
    return [math.log1p(row[k]) for k in FEATURES[:6]]+[row['koi_slogg']]
def eligible(row):
    for f in FEATURES:
        value=row[f]
        if value is None:return 'incomplete_fit'
        if type(value) not in (int,float) or not math.isfinite(value) or abs(value)>1e12:return 'invalid_numeric'
        if f!='koi_slogg' and value<=0:return 'nonpositive_fit'
    return None
def source(p):
    if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=PIN:raise ValueError('unrecognized DR25 source digest')
    x=[];notes=Counter()
    with Path(p).open(newline='') as f:
        rd=csv.DictReader(f)
        if tuple(rd.fieldnames or ())!=('kepid','kepoi_name','koi_pdisposition',*FEATURES):raise ValueError('wrong archive columns')
        for r in rd:
            notes['rows_read']+=1
            row={'kepid':int(r['kepid']),'kepoi_name':r['kepoi_name'],**{k:float(r[k]) if r[k]!='' else None for k in FEATURES}}
            y=r['koi_pdisposition']
            if y not in ('CANDIDATE','FALSE POSITIVE'):notes['no_archive_label']+=1;continue
            reason=eligible(row)
            if reason:notes[reason]+=1;continue
            x.append((row,int(y=='CANDIDATE')))
    if notes['rows_read']!=8054 or len({r['kepoi_name'] for r,y in x})!=len(x):raise ValueError('unexpected archive shape')
    return x,dict(notes)
def fold(host):
    a=hashlib.sha256(('transitbench-v1:'+str(host)).encode()).digest()[0]
    return 'fit' if a<154 else ('dev' if a<205 else 'test')
def sigmoid(v):
    return 1/(1+math.exp(-max(-50,min(50,v))))
def inner(a,b):return sum(x*y for x,y in zip(a,b))
def norm(v,m,s):return [1]+[(a-b)/c for a,b,c in zip(v,m,s)]
def fit(rows,penalty):
    vectors=[features(r) for r,y in rows];m=[mean(c) for c in zip(*vectors)]
    s=[max(1e-8,math.sqrt(mean((a-b)**2 for a in c))) for c,b in zip(zip(*vectors),m)]
    x=[norm(v,m,s) for v in vectors];y=[y for r,y in rows];n=len(y)
    w=[0.0]*len(x[0])
    for _ in range(155):
        d=[sigmoid(inner(w,v))-q for v,q in zip(x,y)]
        for j,col in enumerate(zip(*x)):
            w[j]-=.19*(inner(col,d)/n+(penalty*w[j] if j else 0))
    rnd=lambda v:[round(a,12) for a in v]
    return {'schema':'transitbench-fit-v1','creator':OWNER,'source_sha256':PIN,'means':rnd(m),'scales':rnd(s),'weights':rnd(w),
            'penalty':penalty,'ranges':[[round(min(c),11),round(max(c),11)] for c in zip(*vectors)]}
def predict(w,r):
    return round(sigmoid(inner(w['weights'],norm(features(r),w['means'],w['scales']))),9)
def metric(rows,scores,threshold):
    tp=tn=fp=fn=0
    for (_,y),score in zip(rows,scores):
        p=score>=threshold
        if y and p:tp+=1
        elif not y and not p:tn+=1
        elif p:fp+=1
        else:fn+=1
    return {'rows':len(rows),'tp':tp,'tn':tn,'fp':fp,'fn':fn,'correct':tp+tn,
            'balanced_accuracy':round((tp/(tp+fn)+tn/(tn+fp))/2,8)}
def tuning(rows,scores,candidates):
    return max(((metric(rows,scores,t),t) for t in candidates),key=lambda q:(q[0]['balanced_accuracy'],q[0]['correct'],-q[1]))
def validate(w):
    if type(w) is not dict or w.get('schema')!='transitbench-fit-v1' or w.get('creator')!=OWNER or w.get('source_sha256')!=PIN:raise ValueError('unexpected model')
    for k,n in [('means',7),('scales',7),('weights',8)]:
        v=w[k]
        if type(v) is not list or len(v)!=n or any(type(a) not in (int,float) or not math.isfinite(a) for a in v):
            raise ValueError('malformed fitted vector')
    if min(w['scales'])<=0 or not 0<w['candidate_threshold']<1 or w['reference_snr_threshold']<=0 or w['reference_radius_threshold']<=0:raise ValueError('invalid model scale or threshold')
    if len(w['ranges'])!=7 or any(len(x)!=2 or not all(math.isfinite(t) for t in x) or x[0]>x[1] for x in w['ranges']):raise ValueError('malformed source support')
def review(w,doc):
    validate(w)
    if type(doc) is not dict or set(doc)!={'objects'} or type(doc['objects']) is not list or not 1<=len(doc['objects'])<=500:raise ValueError('expected 1 to 500 objects')
    seen=set();out=[];states=Counter()
    for row in doc['objects']:
        if type(row) is not dict or set(row)!=set(IDS+FEATURES):raise ValueError('unexpected transit fields')
        i=row['kepoi_name'];host=row['kepid']
        if type(host) is not int or host<=0 or type(i) is not str or not re.fullmatch(r'K[0-9]{5}\.[0-9]{2}',i) or i in seen:
            raise ValueError('invalid or duplicate archived object ID')
        seen.add(i);status=eligible(row)
        score=baseline=radius=None
        if status is None:
            if any(q<a-1e-8 or q>b+1e-8 for q,(a,b) in zip(features(row),w['ranges'])):status='outside_fit_support'
            else:
                score=predict(w,row);baseline='candidate_like' if row['koi_model_snr']>=w['reference_snr_threshold'] else 'false_positive_like'
                radius='candidate_like' if row['koi_prad']<=w['reference_radius_threshold'] else 'false_positive_like'
                status='candidate_like' if score>=w['candidate_threshold'] else 'false_positive_like'
        states[status]+=1;out.append({'kepoi_name':i,'kepid':host,'archive_model_status':status,'archive_model_score':score,
                                      'snr_baseline':baseline,'radius_baseline':radius,'object_sha256':sha(row)})
    return {'schema':'transitbench-review-v1','batch_sha256':sha(doc),'model_sha256':sha(w),'counts':dict(states),'objects':out}
def audit(w,doc,prior,labels):
    expected=review(w,doc)
    if expected!=prior:raise ValueError('review does not match batch and model')
    ids={e['kepoi_name']:e for e in expected['objects']}
    if type(labels) is not dict or not labels or not set(labels)<=set(ids):raise ValueError('labels must refer to known reviewed objects')
    selected=[]
    for k,y in sorted(labels.items()):
        if type(y) is not str or y not in ('CANDIDATE','FALSE POSITIVE'):raise ValueError('unexpected independent label')
        o=ids[k];actual='candidate_like' if y=='CANDIDATE' else 'false_positive_like'
        if o['snr_baseline'] is not None:
            selected.append((o['archive_model_status']==actual,o['snr_baseline']==actual,o['radius_baseline']==actual))
    return {'schema':'transitbench-disposition-audit-v1','review_sha256':sha(prior),'labels_sha256':sha(labels),
            'labels_supplied':len(labels),'labels_scored':len(selected),'model_agreements':sum(x for x,y,z in selected),
            'snr_agreements':sum(y for x,y,z in selected),'radius_agreements':sum(z for x,y,z in selected),'unlabelled_ids':sorted(set(ids)-set(labels))}
def train(p,out):
    rows,notes=source(p);split={key:[q for q in rows if fold(q[0]['kepid'])==key] for key in ('fit','dev','test')}
    tr,dv,te=(split[k] for k in ('fit','dev','test'));plans=[]
    for reg in (0.0,.01,.05):
        w=fit(tr,reg);m,t=tuning(dv,[predict(w,r) for r,y in dv],[k/20 for k in range(2,19)])
        plans.append((m,t,w))
    m,t,w=max(plans,key=lambda a:(a[0]['balanced_accuracy'],a[0]['correct'],a[2]['penalty']))
    bs,bt=tuning(dv,[r['koi_model_snr'] for r,y in dv],[6,8,10,12,15,18,22,28,35,45,60,80,120,160])
    rs,rt=tuning(dv,[-r['koi_prad'] for r,y in dv],[-v for v in (1,2,4,6,8,10,12,15,18,20,24,30,40,60)])
    w.update(candidate_threshold=t,reference_snr_threshold=bt,reference_radius_threshold=-rt)
    supported=[q for q in te if all(a-1e-8<=v<=b+1e-8 for v,(a,b) in zip(features(q[0]),w['ranges']))]
    pick={k:len(v) for k,v in split.items()}
    ev={'source_sha256':PIN,'input':notes,'rows':pick,'host_group_counts':{k:len({r['kepid'] for r,y in v}) for k,v in split.items()},
        'holdout_groups_sha256':sha(sorted({r['kepid'] for r,y in te})),'supported_test':len(supported),
        'development_model':m,'development_snr':bs,'development_radius':rs,'chosen_penalty':w['penalty'],'candidate_threshold':t,'snr_threshold':bt,'radius_threshold':-rt,
        'holdout':{'model':metric(supported,[predict(w,r) for r,y in supported],t),
                   'snr_only':metric(supported,[r['koi_model_snr'] for r,y in supported],bt),
                   'radius_only':metric(supported,[-r['koi_prad'] for r,y in supported],rt),
                   'majority':metric(supported,[1.0 if sum(y for r,y in tr)>len(tr)/2 else 0.0 for r,y in supported],.5)}}
    sample=supported[:5];b={'objects':[r for r,y in sample]};rv=review(w,b)
    labs={r['kepoi_name']:('CANDIDATE' if y else 'FALSE POSITIVE') for r,y in sample[:4]}
    out=Path(out);out.mkdir()
    for n,x in [('weights',w),('evaluation',ev),('example',b),('example-result',rv),('example-labels',labs),('example-audit',audit(w,b,rv,labs))]:
        once(out/(n+'.json'),x)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    for name in ('review','audit'):
        a=s.add_parser(name);a.add_argument('batch')
        if name=='audit':a.add_argument('review');a.add_argument('labels')
        a.add_argument('--weights',default=ROOT/'verified-run/weights.json');a.add_argument('--out')
    from transit_tree import options
    options(s)
    a=p.parse_args()
    try:
        if a.cmd in ('tree-fit','tree-review','tree-verify'):
            from transit_tree import execute
            v=execute(a);print(pack(v).decode(),end='');return
        if a.cmd=='train':train(a.source,a.out);return
        w=read(a.weights);b=read(a.batch)
        v=review(w,b) if a.cmd=='review' else audit(w,b,read(a.review),read(a.labels))
        if a.out:once(a.out,v)
        print(pack(v).decode(),end='')
    except (OSError,ValueError,TypeError,KeyError,OverflowError) as e:p.exit(2,'transitbench: '+str(e)+'\n')
if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    main()
