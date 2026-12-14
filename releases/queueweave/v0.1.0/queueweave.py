"""QueueWeave: offline human-reviewed ticket intent routing."""
import argparse,csv,hashlib,json,math,re
from collections import Counter,defaultdict
from pathlib import Path
OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
ROOT=Path(__file__).resolve().parent
SOURCE={'train':'b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b','test':'d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d'}
REV='57ec275d8078af65b7731c2a98be812d844a6d6b'
N=2048
INTENTS=tuple(sorted('activate_my_card age_limit apple_pay_or_google_pay atm_support card_arrival card_delivery_estimate card_linking card_not_working card_acceptance cash_withdrawal_charge contactless_not_working get_disposable_virtual_card get_physical_card supported_cards_and_currencies virtual_card_not_working top_up_limits'.split()))
TOKEN=re.compile(r'[a-z]{2,28}')
PRIVATE=re.compile(r'@|https?://|(?:[0-9][ -]?){5,}|(?:\bpin|\bcvv|\bpassword)\s*[:=]',re.I)
ID=re.compile(r'[a-zA-Z0-9][a-zA-Z0-9._-]{0,70}')
STOP=set('the and for this that please can could should would my your been with how just its is are am to i me a any want know'.split())
def pack(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(pack(x)).hexdigest()
def read(path):
    def hook(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON field')
            d[k]=v
        return d
    with Path(path).open('rb') as f:b=f.read(3_000_001)
    if len(b)>3_000_000:raise ValueError('input exceeds 3 MB')
    return json.loads(b,object_pairs_hook=hook)
def once(p,x):
    with Path(p).open('xb') as f:f.write(pack(x))
def tokens(x):return [w for w in TOKEN.findall(x.casefold()) if w not in STOP]
def bucket(x):return int.from_bytes(hashlib.blake2s(x.encode(),digest_size=4).digest(),'big')%N
def sketch(s):
    t=tokens(s); word={bucket('w:'+v) for v in t};extra=set()
    for a,b in zip(t,t[1:]):extra.add(bucket('q:'+a+' '+b))
    for w in t:
        z='^'+w+'$'
        for j in range(len(z)-2):extra.add(bucket('c:'+z[j:j+3]))
    return {'word':sorted(word),'expanded':sorted(word|extra)}
def parse(directory):
    def get(stage):
        p=directory/(stage+'.csv')
        if hashlib.sha256(p.read_bytes()).hexdigest()!=SOURCE[stage]:raise ValueError('source CSV SHA-256 mismatch: '+stage)
        d=defaultdict(list);counts=Counter()
        with p.open(newline='',encoding='utf-8-sig') as f:
            r=csv.DictReader(f)
            if r.fieldnames!=['text','category']:raise ValueError('unexpected source schema')
            for q in r:
                counts['source_rows']+=1;k=q['category'];v=q['text']
                if k not in INTENTS:continue
                counts['selected_queues']+=1
                if PRIVATE.search(v):counts['discarded_sensitive_pattern']+=1;continue
                h=sha(tokens(v))
                if not tokens(v):counts['discarded_empty']+=1;continue
                d[h].append((k,sketch(v),h))
        result={}
        for h,v in d.items():
            if len({q[0] for q in v})>1:counts['discarded_conflicting_groups']+=1;continue
            counts['duplicate_rows']+=len(v)-1;result[h]=v[0]
        return result,dict(counts)
    tr,a=get('train');te,b=get('test')
    overlap=set(tr)&set(te)
    te={k:v for k,v in te.items() if k not in overlap}
    g=defaultdict(list)
    for v in tr.values():g[v[0]].append(v)
    if set(g)!=set(INTENTS):raise ValueError('one or more predefined service queues missing from upstream')
    fit=[];dev=[]
    for k,q in sorted(g.items()):
        q.sort(key=lambda r:sha(['queueweave-v1',r[2]]));k=max(4,len(q)//5)
        dev+=q[:k];fit+=q[k:]
    return fit,dev,sorted(te.values(),key=lambda r:(r[0],r[2])),{'train_intake':a,'test_intake':b,'heldout_overlapping_groups_excluded':len(overlap)}
def fit(rows,mode):
    df=Counter(str(b) for c,f,h in rows for b in f[mode])
    idf={k:round(math.log((len(rows)+1)/(n+1))+1,8) for k,n in df.items() if 3<=n<.8*len(rows)}
    terms=defaultdict(Counter);n=Counter()
    for c,f,h in rows:
        n[c]+=1;terms[c].update(str(b) for b in f[mode])
    vals={c:{k:round(v*idf[k]/(n[c]+1),8) for k,v in f.items() if v>=2 and k in idf} for c,f in terms.items()}
    scale={c:round(math.sqrt(sum(v*v for v in f.values())),12) for c,f in vals.items()}
    return {'schema':'queueweave-v1','creator':OWNER,'source_sha256':SOURCE,'source_commit':REV,'mode':mode,
            'idf':idf,'weights':vals,'l2':scale,'fitted_counts':dict(n)}
def rank(w,features):
    f=sorted(str(k) for k in features[w['mode']] if str(k) in w['idf'])
    scores={c:sum(p.get(k,0)*w['idf'][k] for k in f)/max(1e-12,w['l2'][c]) for c,p in w['weights'].items()}
    order=sorted(scores,key=lambda k:(-scores[k],k))
    a,b=map(scores.get,order[:2]);return order,round((a-b)/max(1e-12,a+b),9),len(f)
def bench(w,rows):
    preds=[(rank(w,f)[0],c) for c,f,h in rows]
    return {'count':len(rows),'top1':sum(a[0]==b for a,b in preds),'top3':sum(b in a[:3] for a,b in preds)}
def valid(w):
    if type(w) is not dict or w.get('schema')!='queueweave-v1' or w.get('source_sha256')!=SOURCE or w.get('creator')!=OWNER or w.get('source_commit')!=REV:
        raise ValueError('unexpected model identity')
    if set(w['weights'])!=set(INTENTS) or set(w['l2'])!=set(INTENTS) or w['mode'] not in ('word','expanded') or not 0<=w['gate']<=1:
        raise ValueError('invalid trained schema')
    good=lambda x:type(x) in (int,float) and 0<x<=50
    if any(not good(v) for v in w['idf'].values()) or any(not good(v) for v in w['l2'].values()):
        raise ValueError('invalid fitted coefficients')
    for p in w['weights'].values():
        if not set(p)<=set(w['idf']) or any(not good(v) for v in p.values()):raise ValueError('invalid fitted weights')
def clean_features(f):
    if type(f) is not dict or set(f)!={'word','expanded'}:raise ValueError('unexpected sketch fields')
    for q in f.values():
        if type(q) is not list or not len(q)<=N or any(type(v) is not int or not 0<=v<N for v in q) or q!=sorted(set(q)):
            raise ValueError('invalid numeric sketch')
    if not set(f['word'])<=set(f['expanded']):raise ValueError('inconsistent sketch')
    return f
def review(w,doc):
    valid(w)
    if type(doc) is not dict or set(doc)!={'tickets'} or type(doc['tickets']) is not list or not 1<=len(doc['tickets'])<=500:
        raise ValueError('expected 1 to 500 local tickets')
    out=[];seen=set()
    for r in doc['tickets']:
        if type(r) is not dict or set(r) not in ({'id','text'},{'id','features'}):raise ValueError('expected case ID and text or archival sketch')
        i=r['id']
        if type(i) is not str or not ID.fullmatch(i) or i in seen:raise ValueError('invalid or duplicate case ID')
        seen.add(i)
        if 'text' in r:
            s=r['text']
            if type(s) is not str or not 1<=len(s)<=2400:raise ValueError('invalid local text length')
            if PRIVATE.search(s):
                out.append({'id':i,'status':'remove_sensitive_patterns','queues':[],'margin':None,'known_buckets':0});continue
            f=sketch(s)
        else:f=clean_features(r['features'])
        order,g,n=rank(w,f)
        ok=n>=2 and g>=w['gate']
        out.append({'id':i,'status':'suggested_for_review' if ok else 'manual_review','queues':order[:3] if ok else [],'margin':g,'known_buckets':n})
    return {'schema':'queueweave-review-v1','batch_sha256':sha(doc),'model_sha256':sha(w),'tickets':out}
def assign(w,doc,prior,picks):
    if review(w,doc)!=prior:raise ValueError('review does not match the inputs and model')
    by={a['id']:a for a in prior['tickets']}
    if type(picks) is not dict or not picks or not set(picks)<=set(by):raise ValueError('assign known reviewed cases only')
    values=[]
    for i,k in sorted(picks.items()):
        if type(k) is not str or k not in INTENTS:raise ValueError('unsupported support queue')
        if by[i]['status']=='remove_sensitive_patterns':raise ValueError('remove sensitive patterns before assigning')
        values.append({'id':i,'chosen_queue':k,'manual_override':k not in by[i]['queues']})
    return {'schema':'queueweave-assignment-v1','review_sha256':sha(prior),'assigned':values,'unassigned_ids':sorted(set(by)-set(picks))}
def train(a,out):
    tr,dv,te,notes=parse(a)
    opts={m:fit(tr,m) for m in ('word','expanded')}; dev={m:bench(w,dv) for m,w in opts.items()}
    selected=max(opts,key=lambda m:(dev[m]['top1'],dev[m]['top3']));w=opts[selected]
    ranked=[(rank(w,f),c) for c,f,h in dv];gate=[]
    for t in (0,.04,.07,.10,.15,.25,.35):
        hits=[r[0][0]==c for r,c in ranked if r[2]>=2 and r[1]>=t]
        if len(hits)>=len(dv)*.6:gate.append((sum(hits)/len(hits),len(hits),-t))
    w['gate']=-max(gate)[2]
    gate_hits=[r[0][0]==c for c,f,h in te for r in [rank(w,f)] if r[1]>=w['gate'] and r[2]>=2]
    maj=min(w['fitted_counts'],key=lambda c:(-w['fitted_counts'][c],c))
    ev={'source_sha256':SOURCE,'source_commit':REV,'intake':notes,'queues':list(INTENTS),'cohorts':{'fit':len(tr),'dev':len(dv),'test':len(te)},
        'selected':selected,'development':dev,'heldout_sha256':sha(sorted(h for c,f,h in te)),
        'test':{'selected':bench(w,te),'word':bench(opts['word'],te),'expanded':bench(opts['expanded'],te),
                'majority':{'count':len(te),'top1':sum(c==maj for c,f,h in te)},'gate':{'count':len(gate_hits),'top1':sum(gate_hits)}},
        'gate_margin':w['gate']}
    sample=[te[i*max(1,len(te)//5)] for i in range(4)]
    b={'tickets':[{'id':'archive-'+h[:12],'features':f} for c,f,h in sample]}
    rv=review(w,b);picks={b['tickets'][i]['id']:sample[i][0] for i in range(2)}
    out=Path(out);out.mkdir()
    for n,x in [('weights',w),('evaluation',ev),('example',b),('example-result',rv),('example-choices',picks),('example-assignment',assign(w,b,rv,picks))]:
        once(out/(n+'.json'),x)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True)
    t=s.add_parser('train');t.add_argument('source',type=Path);t.add_argument('out')
    for k in ('review','assign'):
        a=s.add_parser(k);a.add_argument('batch')
        if k=='assign':a.add_argument('review');a.add_argument('choices')
        a.add_argument('--out');a.add_argument('--weights',default=ROOT/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.op=='train':train(a.source,a.out);return
        w=read(a.weights);b=read(a.batch);v=review(w,b) if a.op=='review' else assign(w,b,read(a.review),read(a.choices))
        if a.out:once(a.out,v)
        print(pack(v).decode(),end='')
    except (ValueError,KeyError,OSError,TypeError) as e:p.exit(2,'queueweave: '+str(e)+'\n')
if __name__=='__main__':main()
