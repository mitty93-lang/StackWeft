"""Local clock and timer intent routing with a guarded persistent timer queue."""
import argparse, collections, datetime as dt, hashlib, json, math, re, sqlite3, sys
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0'
SCHEMA='deskphrase.intent.v1'
LABELS=('date','time','timer','unsupported')
NEAR={'alarm','cancel','reminder','timezone','calendar','smart_home'}
CLOCK={'time':r'(?:please )?(?:what(?: is| s) (?:the time|it)|tell me the time|give me the time|current time|time now|what time is it)(?: please)?',
       'date':r'(?:please )?(?:what(?: is| s) (?:the date|today s date|the date today)|tell me the date|give me the date|today s date|current date)(?: please)?'}
NUMBERS='zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split()
TIMER=r'(?:please )?(?:set|start|create) (?:a |the )?(?:(\w+) (seconds?|minutes?|hours?) timer|timer for (\w+) (seconds?|minutes?|hours?))(?: please)?'
CLEAN=re.compile(r"[^a-z0-9'?!., ]+",re.ASCII)
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(x):return (json.dumps(x,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n').encode()
def read(p):
    if p.stat().st_size>8_000_000:raise ValueError('input exceeds 8 MB')
    return p.read_bytes()
def norm(x):
    if type(x) is not str or not 1<=len(x)<=350 or any(ord(c)<32 for c in x):raise ValueError('expected one short plain-text command')
    return ' '.join(re.findall(r'[a-z]+|[0-9]+',x.casefold(),re.ASCII))
def tokens(s):
    words=norm(s).split()
    z=['#' if w.isdecimal() else w for w in words]
    return set(z+[' / '.join(p) for p in zip(z,z[1:])])
def source(p):
    raw=read(p)
    if sha(raw)!=PIN:raise ValueError('CLINC source SHA-256 mismatch')
    d=json.loads(raw); seen=set(); corpus={}
    for split in ('train','val','test'):
        y=[]
        for t,l in list(d[split])+list(d['oos_'+split]):
            if l not in LABELS[:3] and l not in NEAR and l!='oos':continue
            k=norm(t)
            if k in seen:continue
            seen.add(k)
            y.append((t,l if l in LABELS[:3] else 'unsupported'))
        corpus[split]=y
    return corpus
def fit(r):
    counts=collections.Counter()
    use=collections.defaultdict(collections.Counter)
    vocab=collections.Counter()
    for t,l in r:
        p=tokens(t);counts[l]+=1;use[l].update(p)
        if l!='unsupported':vocab.update(p)
    features=sorted(vocab,key=lambda x:(-vocab[x],x))[:180]
    out={l:[use[l][v] for v in features] for l in LABELS}
    return {'schema':SCHEMA,'attribution':ATTR,'dataset_sha256':PIN,'features':features,'labels':list(LABELS),
            'document_counts':{l:counts[l] for l in LABELS},'feature_counts':out,'margin':0.0}
def validate(w):
    if type(w) is not dict or set(w)!={'schema','attribution','dataset_sha256','features','labels','document_counts','feature_counts','margin'}:raise ValueError('invalid model envelope')
    if w['schema']!=SCHEMA or w['attribution']!=ATTR or w['dataset_sha256']!=PIN or w['labels']!=list(LABELS):raise ValueError('unrecognized model')
    f=w['features']
    if type(f) is not list or not 1<=len(f)<=200 or any(type(t) is not str or not t or len(t)>100 for t in f) or len(set(f))!=len(f):raise ValueError('invalid vocabulary')
    for l in LABELS:
        n=w['document_counts'][l];row=w['feature_counts'][l]
        if type(n) is not int or not 1<=n<=20000 or type(row) is not list or len(row)!=len(f) or any(type(v) is not int or not 0<=v<=n for v in row):
            raise ValueError('invalid model counts')
    if type(w['margin']) not in (int,float) or not 0<=w['margin']<=50:raise ValueError('invalid margin threshold')
    return w
def classify(w,t):
    x=tokens(t)
    score={}
    for l in LABELS:
        n=w['document_counts'][l];row=w['feature_counts'][l]
        score[l]=sum(math.log((c+1 if f in x else n-c+1)/(n+2)) for f,c in zip(w['features'],row))
    order=sorted(score,key=lambda k:(-score[k],k))
    gap=round(score[order[0]]-score[order[1]],8)
    return {'intent':order[0] if gap>=w['margin'] else 'unsupported','margin':gap}
def measure(w,rows):
    groups={k:[0,0] for k in LABELS}; wrong=0
    for t,y in rows:
        p=classify(w,t)['intent'];groups[y][0]+=int(p==y);groups[y][1]+=1
        wrong+=y=='unsupported' and p!='unsupported'
    return {'per_class':groups,'correct':sum(v[0] for v in groups.values()),'total':sum(v[1] for v in groups.values()),'unsupported_routed':wrong,
            'macro_accuracy':round(sum(n/d for n,d in groups.values())/len(groups),8)}
def train(path,out):
    x=source(path);w=fit(x['train'])
    cv={}
    for threshold in (0,.5,1.,2.,3.,4.,6.,8.):
        w['margin']=threshold
        cv[threshold]=measure(w,x['val'])
    w['margin']=max(cv,key=lambda k:(cv[k]['macro_accuracy'],-cv[k]['unsupported_routed'],k))
    test=x['test'];baselines={}
    # Analysts can see the always-unsupported comparator on class-balanced and raw scores.
    n=sum(y=='unsupported' for _,y in test)
    baselines['always_unsupported']={'correct':n,'total':len(test),'macro_accuracy':0.25}
    e={'development':{str(k):v for k,v in cv.items()},'holdout':measure(w,test),'baselines':baselines,
       'training_records':len(x['train']),'test_sha256':sha(enc(test)),'selected_margin':w['margin']}
    fixed=resolve_now('2026-03-01T12:00:00+00:00')
    guarded={k:0 for k in LABELS}
    for t,y in test:
        guarded[y]+=plan(w,t,fixed)['status'] in ('ready','answer')
    e['guarded_holdout_actions']=guarded
    preferred={}
    for t,y in test:
        if y not in preferred and classify(w,t)['intent']==y:
            preferred[y]=t
    f={'phrases':[preferred[k] for k in LABELS]}
    out.mkdir()
    for name,obj in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',predict(w,f))]:
        (out/(name+'.json')).write_bytes(enc(obj))
    return e
def predict(w,doc):
    validate(w)
    if type(doc) is not dict or set(doc)!= {'phrases'} or type(doc['phrases']) is not list or not 1<=len(doc['phrases'])<=1000:
        raise ValueError('invalid phrase batch')
    return {'predictions':[classify(w,x) for x in doc['phrases']]}
def resolve_now(s):
    t=dt.datetime.fromisoformat(s) if s else dt.datetime.now(dt.timezone.utc)
    if t.tzinfo is None or t.utcoffset() is None:raise ValueError('timestamp must include UTC offset')
    return t.replace(microsecond=0)
def plan(w,phrase,now):
    validate(w); p=classify(w,phrase)
    # Both authentic text classifier and explicit, non-executable syntax must agree.
    if CLEAN.search(phrase.lower()) or ';' in phrase or any(word in norm(phrase).split() for word in ('and','then','next','tomorrow')):return {'status':'not_applied','reason':'unsupported_syntax'}
    x=norm(phrase); r=p['intent']
    if r in CLOCK and re.fullmatch(CLOCK[r],x):
        return {'status':'answer','intent':r,'value':now.date().isoformat() if r=='date' else now.isoformat()}
    m=re.fullmatch(TIMER,x)
    if r=='timer' and m:
        num,unit=m.group(1,2) if m[1] else m.group(3,4)
        n=int(num) if num.isdecimal() and len(num)<6 else NUMBERS.index(num) if num in NUMBERS else 0
        sec=n*(1 if unit.startswith('second') else 60 if unit.startswith('minute') else 3600)
        if 1<=sec<=86400:
            due=(now+dt.timedelta(seconds=sec)).astimezone(dt.timezone.utc).isoformat()
            key=sha(f'timer:{now.astimezone(dt.timezone.utc).isoformat()}:{sec}'.encode())[:24]
            return {'status':'ready','intent':'timer','duration_seconds':sec,'due_utc':due,'id':key}
    return {'status':'not_applied','reason':'no_authorized_action'}
def connect(path,create):
    if path.is_symlink():raise ValueError('timer store may not be a symlink')
    if not create and not path.is_file():raise ValueError('timer store does not exist')
    db=sqlite3.connect(path,timeout=3)
    if create:
        db.execute("CREATE TABLE IF NOT EXISTS timers(id TEXT PRIMARY KEY NOT NULL, due TEXT NOT NULL, seconds INTEGER NOT NULL, state TEXT NOT NULL CHECK(state IN ('scheduled','cancelled')))")
    return db
def operate(path,key=None,ready=None):
    with connect(path,ready is not None) as c:
        if ready is not None:
            action=c.execute("INSERT OR IGNORE INTO timers VALUES(?,?,?,'scheduled')",(ready['id'],ready['due_utc'],ready['duration_seconds']))
            r=c.execute("SELECT state FROM timers WHERE id=?",(ready['id'],)).fetchone()
            return {**ready,'status':r[0],'inserted':bool(action.rowcount)}
        if key is not None:
            if not re.fullmatch('[0-9a-f]{24}',key):raise ValueError('invalid timer ID')
            u=c.execute("UPDATE timers SET state='cancelled' WHERE id=? AND state='scheduled'",(key,))
            return {'id':key,'cancelled':bool(u.rowcount)}
        return {'timers':[dict(zip(('id','due_utc','duration_seconds','status'),row))
                          for row in c.execute("SELECT id,due,seconds,state FROM timers ORDER BY due,id LIMIT 10000")]}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
    a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('batch',type=Path)
    a=s.add_parser('route');a.add_argument('weights',type=Path);a.add_argument('phrase');a.add_argument('--now');a.add_argument('--apply',type=Path)
    a=s.add_parser('list');a.add_argument('store',type=Path)
    a=s.add_parser('cancel');a.add_argument('store',type=Path);a.add_argument('id')
    q=p.parse_args()
    try:
        code=0
        if q.cmd=='train':r=train(q.source,q.out)
        elif q.cmd=='predict':r=predict(json.loads(read(q.weights)),json.loads(read(q.batch)))
        elif q.cmd=='route':
            r=plan(json.loads(read(q.weights)),q.phrase,resolve_now(q.now))
            if r['status']=='not_applied':code=1
            if q.apply and r['status']=='ready':r=operate(q.apply,ready=r)
        else:r=operate(q.store,getattr(q,'id',None))
        sys.stdout.buffer.write(enc(r));return code
    except (ValueError,OSError,KeyError,TypeError,OverflowError,sqlite3.Error) as ex:print(f'DeskPhrase: {ex}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
