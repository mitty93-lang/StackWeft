"""Offline text and SVG review of recorded hand-movement paths."""
import argparse,hashlib,html,json,math,re
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile
OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE='486f22f63919002a991be4042d7c7489a56cbd5f40f2930a24f80744c93e7105'
HERE=Path(__file__).resolve().parent
CLASSES=tuple(str(i) for i in range(1,16))
STYLE={'last':2,'raw':24,'shape':24,'velocity':46}
LABELS=dict(zip(CLASSES,('Arcing swing','Side-to-side swing','Up-down swing','Counterclockwise arc','Clockwise arc','Circle','Lateral line','Vertical line','Lateral zigzag','Vertical zigzag','Lateral wave','Vertical wave','Upward-facing curve','Downward-facing curve','Trembling path')))
def pack(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(pack(x)).hexdigest()
def once(p,b):
    with Path(p).open('xb') as f:f.write(b)
def unique(items):
    d={}
    for k,v in items:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def read(p):
    with Path(p).open('rb') as f:b=f.read(2_000_001)
    if len(b)>2_000_000:raise ValueError('input exceeds 2 MB')
    return json.loads(b,object_pairs_hook=unique)
def points(x):
    if type(x) is not list or len(x)!=45 or any(type(v) is not list or len(v)!=2 for v in x):raise ValueError('expected 45 ordered coordinate pairs')
    if any(type(a) not in (int,float) or not 0<=a<=1 for v in x for a in v):raise ValueError('coordinates must be finite numbers from 0 to 1')
    return [[round(float(a),9) for a in v] for v in x]
def parse(p):
    if hashlib.sha256(Path(p).read_bytes()).hexdigest()!=SOURCE:raise ValueError('upstream SHA-256 differs')
    with ZipFile(p) as z: raw=z.read('movement_libras.data').decode('ascii')
    bank=defaultdict(list);n=0
    for line in raw.splitlines():
        if not line.strip():continue
        *cols,k=line.split(',');k=k.strip();x=list(map(float,cols))
        if k not in CLASSES or len(x)!=90:raise ValueError('bad archive row')
        v=points([x[j:j+2] for j in range(0,90,2)]);bank[sha(v)].append((k,v));n+=1
    if n!=360:raise ValueError('unrecognized archive size')
    clans=defaultdict(list);conflict=0
    for d,b in bank.items():
        if len({k for k,v in b})!=1:conflict+=1;continue
        k,v=b[0];clans[k].append((k,v,d))
    tr=[];dv=[];te=[]
    for k,v in sorted(clans.items()):
        v.sort(key=lambda x:hashlib.sha256(('strokeatlas-v1:'+x[2]).encode()).hexdigest())
        a=max(1,len(v)//4);b=max(1,len(v)//5)
        if a+b>=len(v):raise ValueError('insufficient distinct class windows')
        te+=v[:a];dv+=v[a:a+b];tr+=v[a+b:]
    return tr,dv,te,n-len(bank),conflict
def view(x,mode):
    if mode=='last':return x[-1]
    xs=x[::4]
    if mode=='raw':return [a for v in xs for a in v]
    a=sum(v[0] for v in xs)/len(xs);b=sum(v[1] for v in xs)/len(xs)
    r=max(.04,max(math.hypot(q-a,c-b) for q,c in xs))
    out=[(q-c)/r for v in xs for q,c in zip(v,(a,b))]
    if mode=='velocity':out+=[1.8*(b-a)/r for f,g in zip(xs,xs[1:]) for a,b in zip(f,g)]
    return out
def fit(rows,mode):
    t=defaultdict(list)
    for k,v,h in rows:t[k].append([round(a,9) for a in view(v,mode)])
    return {'schema':'strokeatlas-v1','creator':OWNER,'source_sha256':SOURCE,'mode':mode,'templates':dict(t)}
def rank(w,v):
    f=view(v,w['mode']);scores={}
    for c,bank in w['templates'].items():
        vals=sorted(sum((a-b)**2 for a,b in zip(y,f))/len(f) for y in bank)
        scores[c]=sum(vals[:2])/min(2,len(vals))
    order=sorted(scores,key=lambda c:(scores[c],int(c)));a,b=map(scores.get,order[:2])
    return order,round((b-a)/max(1e-12,a+b),9),round(math.sqrt(a),9)
def evaluate(w,rows):
    pred=[(rank(w,v)[0],k) for k,v,h in rows]
    return {'rows':len(pred),'top1':sum(a[0]==b for a,b in pred),'top3':sum(b in a[:3] for a,b in pred)}
def valid(w):
    if w.get('creator')!=OWNER or w.get('source_sha256')!=SOURCE or w.get('schema')!='strokeatlas-v1':raise ValueError('unexpected model identity')
    n=STYLE[w['mode']]
    if sorted(w['templates'])!=sorted(CLASSES):raise ValueError('incomplete model')
    for rows in w['templates'].values():
        if type(rows) is not list or not 1<=len(rows)<=360:raise ValueError('malformed template bank')
        if any(type(v) is not list or len(v)!=n or any(type(a) not in (int,float) or not -100<=a<=100 for a in v) for v in rows):raise ValueError('malformed template vector')
    g=w['gate']
    if type(g) is not list or len(g)!=2 or any(type(v) not in (int,float) or not 0<=v<=1 for v in g):raise ValueError('malformed gate')
def summarize(x):
    px,py=zip(*x)
    return {'start':x[0],'end':x[-1],'bounds':[min(px),min(py),max(px),max(py)],
            'travel':round(sum(math.dist(a,b) for a,b in zip(x,x[1:])),8)}
def review(w,b):
    valid(w)
    if type(b) is not dict or set(b)!= {'paths'} or type(b['paths']) is not list or not 1<=len(b['paths'])<=100:raise ValueError('one to 100 paths required')
    out=[];ids=set()
    for d in b['paths']:
        if type(d) is not dict or set(d)!={'id','points'}:raise ValueError('expected ID and points')
        i=d['id']
        if type(i) is not str or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',i) or i in ids:raise ValueError('invalid or repeated ID')
        ids.add(i);x=points(d['points']);g=summarize(x);r,m,e=rank(w,x)
        shown=m>=w['gate'][0] and e<=w['gate'][1] and g['travel']>=.025
        out.append({'id':i,'path_sha256':sha(x),'geometry':g,'model_margin':m,'model_distance':e,
                    'candidate_classes':r[:3] if shown else [],'status':'candidate_review' if shown else 'unclassified'})
    return {'schema':'strokeatlas-review-v1','batch_sha256':sha(b),'model_sha256':sha(w),'rows':out}
def report(w,b):
    checked=review(w,b);body=[]
    for item,a in zip(b['paths'],checked['rows']):
        i=html.escape(a['id']);g=a['geometry'];x=points(item['points'])
        lead=f'Start {g["start"]}. End {g["end"]}. Total path length {g["travel"]}.'
        line=' '.join(f'{10+180*a:.3f},{10+180*b:.3f}' for a,b in x)
        s,t=x[0];u,v=x[-1]
        labels=', '.join(f'{k} ({LABELS[k]})' for k in a['candidate_classes']) or 'unclassified'
        body.append(f'<section><h2>{i}</h2><p>Movement class candidates: {labels}.</p><p>{lead}</p>'
                    f'<svg role="img" aria-label="{html.escape(lead)}" viewBox="0 0 200 200" width="240" height="240">'
                    f'<polyline points="{line}" stroke="#17466c" stroke-width="4" fill="none"/>'
                    f'<circle cx="{10+180*s:.3f}" cy="{10+180*t:.3f}" r="6" fill="#036d32"/>'
                    f'<rect x="{6+180*u:.3f}" y="{6+180*v:.3f}" width="8" height="8" fill="#8a2424"/>'
                    '</svg><p>Circle: start. Square: end. Recorded coordinate axes.</p></section>')
    return ('<!doctype html><html lang="en"><head><meta charset="utf-8"><title>StrokeAtlas</title>'
            '<meta name="viewport" content="width=device-width, initial-scale=1"><style>body{font:1.1rem system-ui;color:#172b3c;background:white;max-width:62rem;margin:1rem auto;padding:0 1rem}section{border-block-start:1px solid #8298a8}</style></head>'
            '<body><h1>StrokeAtlas movement review</h1><p>Candidate numbers describe archived movement classes, not words or translations.</p>'
            +''.join(body)+'</body></html>\n').encode()
def train(src,out):
    tr,dv,te,reps,bad=parse(src)
    by={m:fit(tr,m) for m in STYLE}; dev={m:evaluate(w,dv) for m,w in by.items()}
    best=max(STYLE,key=lambda k:(dev[k]['top1'],dev[k]['top3'],-list(STYLE).index(k)))
    w=by[best];live=[(rank(w,p),k) for k,p,h in dv];grid=[]
    for g in (0,.04,.1,.18,.28):
        for c in (.10,.20,.35,.60,1):
            yes=[r[0][0]==k for r,k in live if r[1]>=g and r[2]<=c]
            if len(yes)>=len(dv)//2:grid.append((sum(yes)/len(yes),len(yes),-g,c))
    _,_,g,c=max(grid);w['gate']=[-g,c]
    passed=[]
    for k,p,h in te:
        r,m,d=rank(w,p)
        if m>=-g and d<=c and summarize(p)['travel']>=.025:passed.append(r[0]==k)
    e={'source_sha256':SOURCE,'cohorts':{'fit':len(tr),'development':len(dv),'holdout':len(te)},'duplicates':reps,'conflicts':bad,
       'holdout_sha256':sha(sorted(h for _,_,h in te)),'selected':best,'development':dev,
       'test':{'selected':evaluate(w,te),'last':evaluate(by['last'],te),'raw':evaluate(by['raw'],te),
               'majority':{'rows':len(te),'top1':sum(k=='1' for k,p,h in te)},
               'reviewed':{'rows':len(passed),'top1':sum(passed)}},'gate':w['gate']}
    batch={'paths':[{'id':'archive-'+h[:12],'points':p} for k,p,h in te[::max(1,len(te)//4)][:4]]}
    out=Path(out);out.mkdir()
    for f,x in [('weights',w),('evaluation',e),('example',batch),('example-result',review(w,batch))]:once(out/(f+'.json'),pack(x))
    once(out/'example-report.html',report(w,batch))
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    for name in ('review','report'):
        a=s.add_parser(name);a.add_argument('batch');a.add_argument('--output',required=name=='report')
        a.add_argument('--weights',default=HERE/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.op=='train':train(a.source,a.out);return
        w=read(a.weights);b=read(a.batch);v=report(w,b) if a.op=='report' else pack(review(w,b))
        if a.output:once(a.output,v)
        if a.op=='review':print(v.decode(),end='')
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:p.exit(2,'strokeatlas: '+str(e)+'\n')
if __name__=='__main__':main()
