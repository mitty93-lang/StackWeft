"""TraceBench: offline triage and reviewed maintenance queue for recorded robot effort windows."""
import argparse
from collections import Counter,defaultdict
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import mean
from zipfile import ZipFile

OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE='cdfbe0b260f4a21c5249fe0da4b1baf4041959663a9182253885ee1f41a4568e'
ROOT=Path(__file__).resolve().parent
STAGES=('lp1','lp2','lp3','lp4','lp5')
FEATURES={'endpoint':6,'level':12,'shape':24}
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')

def dump(obj):
    return (json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'),sort_keys=True)+'\n').encode()

def digest(obj):
    return hashlib.sha256(dump(obj)).hexdigest()

def strict(pairs):
    d={}
    for k,v in pairs:
        if k in d: raise ValueError('duplicate field: '+k)
        d[k]=v
    return d

def read(path):
    with Path(path).open('rb') as f: raw=f.read(3_000_001)
    if len(raw)>3_000_000: raise ValueError('JSON exceeds 3 MB')
    return json.loads(raw,object_pairs_hook=strict)

def write(path,obj):
    with Path(path).open('xb') as f:f.write(dump(obj))

def window(x):
    if type(x) is not list or len(x)!=15: raise ValueError('expected exactly 15 samples')
    for row in x:
        if type(row) is not list or len(row)!=6:raise ValueError('expected exactly six recorded channels per sample')
        if any(type(v) is not int or not -100_000<=v<=100_000 for v in row): raise ValueError('expects bounded integer measurement units')
    return x

def read_source(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE: raise ValueError('wrong source SHA-256')
    data=[]
    with ZipFile(path) as z:
        for stage in STAGES:
            # Deliberately read only numeric text, never extract or run source archive extras.
            text=z.read(stage+'.data').decode('ascii')
            label=None; seq=[]
            for line in text.splitlines():
                line=line.strip()
                if not line:continue
                if re.fullmatch(r'[a-z_]+',line):
                    if label is not None:data.append((stage,label,window(seq)))
                    label=line;seq=[]
                else:
                    if label is None:raise ValueError('unexpected trace before class')
                    seq.append([int(s) for s in line.split()])
            if label is not None:data.append((stage,label,window(seq)))
    if len(data)!=463:raise ValueError('unexpected archived window count')
    return data

def split(data):
    exact=defaultdict(list)
    for stage,label,x in data:
        exact[stage,digest(x)].append((label,x))
    by_class=defaultdict(list); dup=conflicts=0
    for (stage,h),rows in exact.items():
        dup+=len(rows)-1
        if len({y for y,_ in rows})!=1: conflicts+=1;continue
        label,x=rows[0]
        by_class[stage,label].append((h,x))
    fit=[];development=[];holdout=[]
    for (stage,label),rows in sorted(by_class.items()):
        rows.sort(key=lambda q:hashlib.sha256(('tracebench-v1:'+q[0]).encode()).hexdigest())
        n=len(rows);te=max(1,int(.25*n));dv=max(1,int(.2*n))
        if n<=te+dv:raise ValueError('class has too few unique windows for disjoint evaluation')
        holdout.extend((stage,label,x,h) for h,x in rows[:te])
        development.extend((stage,label,x,h) for h,x in rows[te:te+dv])
        fit.extend((stage,label,x,h) for h,x in rows[te+dv:])
    return fit,development,holdout,{'exact_duplicates_removed':dup,'conflicting_groups_removed':conflicts}

def feature(x,view):
    if view=='endpoint':return x[-1]
    out=[]
    for v in zip(*x):
        m=mean(v);dev=math.sqrt(mean((a-m)**2 for a in v))
        out.extend([m,dev])
        if view=='shape':
            out.extend([mean(v[-4:])-mean(v[:4]),max(v)-min(v)])
    return out

def unit(values,m,sd):
    return [round((v-c)/s,9) for v,c,s in zip(values,m,sd)]

def fit_profile(rows,view,style):
    sub={}
    for stage in STAGES:
        selected=[(label,feature(r,view)) for name,label,r,_ in rows if name==stage]
        vectors=[x for _,x in selected]
        center=[round(mean(v),9) for v in zip(*vectors)]
        scale=[round(max(1e-9,math.sqrt(mean((x-m)**2 for x in v))),9) for m,v in zip(center,zip(*vectors))]
        trained=defaultdict(list)
        for y,x in selected:trained[y].append(unit(x,center,scale))
        sub[stage]={'center':center,'scale':scale,'counts':{k:len(v) for k,v in sorted(trained.items())}}
        if style=='centroid':
            sub[stage]['means']={y:[round(mean(c),9) for c in zip(*rows)] for y,rows in sorted(trained.items())}
        else:sub[stage]['prototypes']=dict(sorted(trained.items()))
    return {'schema':'tracebench-fit-v1','creator':OWNER,'source_sha256':SOURCE,'style':style,'view':view,'stages':sub}

def ranking(model,stage,x):
    stage_fit=model['stages'][stage]
    u=unit(feature(x,model['view']),stage_fit['center'],stage_fit['scale'])
    def sq(v):return sum((a-b)**2 for a,b in zip(u,v))
    if model['style']=='centroid':
        value={k:sq(v) for k,v in stage_fit['means'].items()}
    else:
        value={}
        for k,prototypes in stage_fit['prototypes'].items():
            nearest=sorted(sq(v) for v in prototypes)
            take=min(3,len(nearest));value[k]=sum(nearest[:take])/take
    rank=sorted(value,key=lambda label:(value[label],label))
    a,b=[value[k] for k in rank[:2]]
    gap=(b-a)/max(1e-9,a+b)
    return rank,round(gap,9),round(math.sqrt(a/len(u)),9)

def majority(profile,stage):
    counts=profile['stages'][stage]['counts']
    return min(counts,key=lambda k:(-counts[k],k))

def score(profile,rows,method='model'):
    c=defaultdict(Counter);ok=0
    for stage,label,x,_ in rows:
        top=majority(profile,stage) if method=='majority' else ranking(profile,stage,x)[0][0]
        c[stage,label]['total']+=1
        c[stage,label]['correct']+=int(top==label);ok+=int(top==label)
    return {'total':len(rows),'correct':ok,'macro_recall':round(mean(q['correct']/q['total'] for q in c.values()),8)}

def tuning(profile,rows):
    metrics={}
    entries=[(ranking(profile,s,x),y) for s,y,x,h in rows]
    for gap in (0,.05,.10,.20,.35):
        for radius in (.8,1.2,1.8,3.0):
            keep=[rank[0]==y for (rank,margin,dist),y in entries if margin>=gap and dist<=radius]
            if len(keep)>=len(rows)//2:
                metrics[f'{gap}:{radius}']={'selected':len(keep),'correct':sum(keep),'accuracy':round(mean(keep),8)}
    if not metrics:raise ValueError('no development operating point covers half the windows')
    selected=max(sorted(metrics),key=lambda k:(metrics[k]['accuracy'],metrics[k]['selected']))
    return [float(x) for x in selected.split(':')],metrics

def make_case(item):
    s,y,x,h=item
    return {'case_id':s+'-'+h[:12],'phase':s,'samples':x}

def check_batch(doc):
    if type(doc) is not dict or set(doc)!={'cases'} or type(doc['cases']) is not list or not 1<=len(doc['cases'])<=500:
        raise ValueError('one to 500 cases required')
    seen=set()
    for row in doc['cases']:
        if type(row) is not dict or set(row)!={'case_id','phase','samples'}:raise ValueError('unexpected case fields')
        name=row['case_id']
        if type(name) is not str or not ID.fullmatch(name) or name in seen:raise ValueError('invalid or repeated case ID')
        seen.add(name)
        if row['phase'] not in STAGES: raise ValueError('unknown maintenance phase')
        window(row['samples'])
    return doc

def validate(model):
    if type(model) is not dict or set(model)!={'schema','creator','source_sha256','style','view','stages','review_gate'}:
        raise ValueError('unrecognized trained model fields')
    if model['schema']!='tracebench-fit-v1' or model['source_sha256']!=SOURCE or model['creator']!=OWNER:
        raise ValueError('unrecognized trained model identity')
    view=model['view'];style=model['style'];gate=model['review_gate']
    if type(view) is not str or view not in FEATURES or style not in ('centroid','exemplars'):
        raise ValueError('unrecognized trained feature contract')
    def numeric(v):return type(v) in (int,float) and -1e8<=v<=1e8
    if type(gate) is not list or len(gate)!=2 or not all(numeric(v) for v in gate) or not (0<=gate[0]<=1 and 0<gate[1]<=100):
        raise ValueError('invalid trained review gate')
    def vec(x):
        if type(x) is not list or len(x)!=FEATURES[view] or not all(numeric(v) for v in x):
            raise ValueError('malformed model vector')
    stages=model['stages'];fitkey='means' if style=='centroid' else 'prototypes'
    if type(stages) is not dict or set(stages)!=set(STAGES): raise ValueError('incomplete model phases')
    for fit in stages.values():
        if type(fit) is not dict or set(fit)!={'center','scale','counts',fitkey}:raise ValueError('malformed model phase')
        vec(fit['center']);vec(fit['scale'])
        if min(fit['scale'])<=0:raise ValueError('nonpositive model scale')
        counts=fit['counts'];bank=fit[fitkey]
        if type(counts) is not dict or type(bank) is not dict or set(counts)!=set(bank) or len(bank)<2:
            raise ValueError('incomplete model class bank')
        for k,v in bank.items():
            if not ID.fullmatch(k) or type(counts[k]) is not int or not 1<=counts[k]<=500:raise ValueError('invalid model class')
            if style=='centroid':vec(v)
            else:
                if type(v) is not list or len(v)!=counts[k]:raise ValueError('malformed learned exemplars')
                for x in v:vec(x)
    return model

def triage(doc,model):
    check_batch(doc)
    validate(model)
    counts=Counter(); rows=[]
    min_gap,max_radius=model['review_gate']
    for case in doc['cases']:
        rank,gap,dist=ranking(model,case['phase'],case['samples'])
        status='label_for_review' if gap>=min_gap and dist<=max_radius else 'unclassified_review_required'
        counts[status]+=1
        rows.append({'case_id':case['case_id'],'phase':case['phase'],'status':status,'candidate_label':rank[0] if status=='label_for_review' else None,
                     'model_spacing':gap,'model_distance':dist,'trace_sha256':digest(case['samples'])})
    return {'schema':'tracebench-review-v1','batch_sha256':digest(doc),'model_sha256':digest(model),'counts':dict(counts),'rows':rows}

def register(doc,model,review,actions):
    if review!=triage(doc,model):raise ValueError('review does not match source batch and model')
    rows={r['case_id']:r for r in review['rows']}
    if type(actions) is not dict or not actions or not set(actions)<=set(rows):raise ValueError('only captured cases can be routed')
    states={'inspect_recording','recheck_instrumentation','defer'}
    queue=[]
    for name,action in sorted(actions.items()):
        if type(action) is not str or action not in states:raise ValueError('unrecognized maintenance desk disposition')
        queue.append(dict(rows[name],desk_disposition=action))
    return {'schema':'tracebench-queue-v1','review_sha256':digest(review),'batch_sha256':review['batch_sha256'],
            'model_sha256':review['model_sha256'],'unrouted_case_ids':sorted(set(rows)-set(actions)),'queue':queue}

def training(path,out):
    train,dev,test,notes=split(read_source(path))
    options=[('endpoint','centroid'),('level','centroid'),('shape','centroid'),('level','exemplars'),('shape','exemplars')]
    cand={a+'_'+b:fit_profile(train,a,b) for a,b in options}
    dev_metrics={key:score(model,dev) for key,model in cand.items()}
    chosen=max(sorted(cand),key=lambda k:(dev_metrics[k]['macro_recall'],dev_metrics[k]['correct']))
    gate,gate_dev=tuning(cand[chosen],dev)
    model=cand[chosen]; model['review_gate']=gate
    test_stats=score(model,test);last=score(cand['endpoint_centroid'],test);popular=score(model,test,'majority')
    reviewed=[[ranking(model,s,x),y] for s,y,x,h in test]
    gated=[rank[0]==y for (rank,margin,dist),y in reviewed if margin>=gate[0] and dist<=gate[1]]
    ev={'source_sha256':SOURCE,'splits':{'train':len(train),'dev':len(dev),'test':len(test)},'split_notes':notes,
        'test_fingerprints_sha256':digest(sorted((s,h) for s,y,x,h in test)),'selected_on_development':chosen,
        'validation':dev_metrics,'validation_review_gate':gate_dev,'review_gate':gate,
        'test':{'selected':test_stats,'last_sample_centroid':last,'majority':popular,'routed':{'total':len(gated),'correct':sum(gated)}}}
    # One authentic held-out window per operational phase, chosen only by deterministic split order.
    selected=[next(t for t in test if t[0]==s) for s in STAGES]
    ex={'cases':[make_case(item) for item in selected]}; review=triage(ex,model)
    actions={ex['cases'][0]['case_id']:'inspect_recording',ex['cases'][1]['case_id']:'recheck_instrumentation'}
    queue=register(ex,model,review,actions)
    out=Path(out);out.mkdir()
    for name,value in [('weights',model),('evaluation',ev),('example',ex),('example-result',review),('example-dispositions',actions),('example-queue',queue)]:
        write(out/(name+'.json'),value)

def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    t=s.add_parser('train');t.add_argument('archive');t.add_argument('out')
    v=s.add_parser('review');v.add_argument('batch');v.add_argument('--weights',default=ROOT/'verified-run/weights.json');v.add_argument('--out')
    q=s.add_parser('queue');q.add_argument('batch');q.add_argument('review');q.add_argument('dispositions');q.add_argument('out');q.add_argument('--weights',default=ROOT/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.cmd=='train':training(a.archive,a.out);return
        model=read(a.weights);batch=read(a.batch)
        result=triage(batch,model) if a.cmd=='review' else register(batch,model,read(a.review),read(a.dispositions))
        if a.out:write(a.out,result)
        print(dump(result).decode(),end='')
    except (ValueError,TypeError,KeyError,OSError) as e:p.exit(2,'tracebench: '+str(e)+'\n')

if __name__=='__main__':main()
