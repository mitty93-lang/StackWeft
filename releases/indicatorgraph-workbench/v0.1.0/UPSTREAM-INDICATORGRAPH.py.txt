"""Offline WDI metadata graph and curator review for provisional topic suggestions."""
import argparse,collections,csv,hashlib,json,math,re,sys,unicodedata
from pathlib import Path
from fetch_catalog import URL,stable
CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
HOME=Path(__file__).resolve().parent
ID=re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]{1,69}$')
STOP=set('a an and as at by for from in into of on or per the to with without total value percent'.split())
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
    def unique(pairs):
        q={}
        for k,v in pairs:
            if k in q:raise ValueError('duplicate JSON field')
            q[k]=v
        return q
    return json.loads(Path(p).read_bytes(),object_pairs_hook=unique)
def text(s):
    if type(s) is not str or not 1<=len(s)<=350 or not s.replace(chr(160),' ').isprintable():raise ValueError('invalid title or search text')
    return s
def tokens(s):
    return [t for t in re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',text(s)).casefold()) if t not in STOP and len(t)>1]
def features(s,kind):
    ts=tokens(s);r=set(ts)
    if kind=='word':return {'w:'+k for k in r}
    if kind!='both':raise ValueError('unrecognized features')
    return {'w:'+k for k in r}|{'c:'+g[i:i+3] for k in r for g in ['_'+k+'_'] for i in range(len(g)-2)}
def graph(src):
    if type(src) is not dict or src.get('source')!=URL or type(src.get('nodes')) is not list or not 100<=len(src['nodes'])<=5000 or not isinstance(src.get('topics'),dict):raise ValueError('invalid metadata graph')
    topics=src['topics']; nodes={}
    if any(not k.isdecimal() or not text(v) for k,v in topics.items()):raise ValueError('invalid official topic')
    for n in src['nodes']:
        c=n['code']
        if type(c) is not str or not ID.fullmatch(c) or c in nodes or type(n['topics']) is not list or len(set(n['topics']))!=len(n['topics']) or not set(n['topics'])<=set(topics):
            raise ValueError('invalid indicator or topic edge')
        text(n['title']);nodes[c]=n
    return nodes
def family(code):
    return '.'.join(re.split(r'[._]',code.casefold())[:2])
def split(nodes):
    # Stable, blocked by prefix; the bucket does not depend on topic labels.
    s={k:[] for k in ('train','development','test')}
    for r in nodes.values():
        if not r['topics']:continue
        b=int(sha(('indicatorgraph1:'+family(r['code'])).encode())[:8],16)%10
        s['train' if b<6 else 'development' if b<8 else 'test'].append(r)
    return s
def fit(rows,kind):
    fs=[features(x['title'],kind) for x in rows]
    df=collections.Counter(it for x in fs for it in x)
    vocabulary={k:round(math.log((1+len(fs))/(1+n))+1,8) for k,n in df.items() if n>=2}
    mass=collections.defaultdict(collections.Counter)
    count=collections.Counter()
    for r,terms in zip(rows,fs):
        for y in r['topics']:
            count[y]+=1
            mass[y].update(sorted(terms&vocabulary.keys()))
    profiles={}
    for y,c in mass.items():
        vec={k:round(v*vocabulary[k],8) for k,v in c.items()}
        norm=math.sqrt(math.fsum(v*v for v in vec.values()))
        profiles[y]={k:round(v/norm,9) for k,v in vec.items()} if norm else {}
    return dict(schema='indicatorgraph-tfidf-v1',creator=CREATOR,kind=kind,idf=vocabulary,profiles=profiles,training_counts=dict(count))
def ranked(w,title):
    counts=w['training_counts']
    q={k:w['idf'][k] for k in features(title,w['kind'])&w['idf'].keys()}
    if not q:return []
    d=[]
    for y in counts:
        profile=w['profiles'][y]
        cs=math.fsum(val*profile.get(k,0) for k,val in q.items())
        if cs>0:d.append((y,cs,[k for k in sorted(q) if k.startswith('w:') and k in profile]))
    return sorted(d,key=lambda x:(-round(x[1],12),-counts[x[0]],int(x[0])))[:3]
def popularity(w):
    return sorted(w['training_counts'],key=lambda k:(-w['training_counts'][k],int(k)))[:3]
def keyword(topics,w,title):
    a=set(tokens(title));r=popularity(w)
    return (sorted(w['training_counts'],key=lambda k:(-len(a&set(tokens(topics[k]))),-w['training_counts'][k],int(k))) if a else r)[:3]
def eval_rows(rows,pred):
    hits=first=covered=0
    for r in rows:
        a=pred(r['title']);truth=set(r['topics'])
        hits+=bool(truth&set(a));first+=bool(a and a[0] in truth);covered+=bool(a)
    return dict(rows=len(rows),top1_hit=first,top3_hit=hits,rows_suggested=covered)
def validate_model(w,src):
    if type(w) is not dict or w.get('creator')!=CREATOR or w.get('schema')!='indicatorgraph-tfidf-v1' or w.get('snapshot_sha256')!=sha(stable(src)):
        raise ValueError('weights and snapshot do not match')
    if not set(w['profiles'])<=set(src['topics']) or set(w['profiles'])!=set(w['training_counts']):
        raise ValueError('invalid topic profile')
    return w
def show(src,code):
    d=graph(src)
    if code not in d:raise ValueError('unknown official indicator code')
    r=d[code]
    return {**r,'source_status':'official','official_url':'https://data.worldbank.org/indicator/'+code,
            'paths':[{'indicator':code,'relation':'official_topic','topic_id':k,'topic':src['topics'][k]} for k in r['topics']]}
def by_topic(src,k):
    ns=graph(src)
    if k not in src['topics']:raise ValueError('unknown topic')
    return {'topic':src['topics'][k],'topic_id':k,'indicators':[{'code':r['code'],'title':r['title']} for r in ns.values() if k in r['topics']]}
def search(src,query,limit=10):
    ns=graph(src); terms=set(tokens(query))
    if not terms:raise ValueError('search needs at least one indexable word')
    if type(limit) is not int or not 1<=limit<=50:raise ValueError('search limit 1 to 50')
    hits=[]
    for r in ns.values():
        found=terms&set(tokens(r['title']))
        if found:hits.append((len(found),r['code'],r['title'],sorted(found)))
    return [{'code':k,'title':v,'matched':m} for _,k,v,m in sorted(hits,key=lambda r:(-r[0],r[1]))[:limit]]
def review(src,w,external):
    validate_model(w,src)
    ns=graph(src)
    if type(external) is not list or not 1<=len(external)<=10000:raise ValueError('invalid external input list')
    seen=set();out=[]
    for r in external:
        if type(r) is not dict or set(r) not in ({'key','title'},{'key','title','code'}) or type(r['key']) is not str or not 1<=len(r['key'])<=120 or not r['key'].isprintable() or r['key'] in seen:
            raise ValueError('invalid or repeated intake key')
        title=text(r['title']);seen.add(r['key'])
        if 'code' in r:
            c=r['code']
            if type(c) is not str or c not in ns or ns[c]['title']!=title:raise ValueError('supplied code and official title do not match')
            q=show(src,c)
            out.append({'key':r['key'],'title':title,'status':'official','code':c,'relations':q['paths']})
        else:
            v=ranked(w,title)
            out.append({'key':r['key'],'title':title,'status':'provisional_review' if v else 'unknown','suggestions':[{'topic_id':k,'topic':src['topics'][k],'overlap_terms':[x[2:] for x in m][:8]} for k,_,m in v]})
    return out
def export_review(src,items,approved):
    graph(src)
    if type(items) is not list or type(approved) is not list or not 1<=len(approved)<=10000:
        raise ValueError('invalid review or approval list')
    known={}
    for r in items:
        k=r['key']
        if k in known:raise ValueError('repeated review key')
        known[k]=r
    seen=set();edges=[]
    for event in approved:
        if type(event) is not dict or set(event)!={'key','topic_id','approved'} or type(event['approved']) is not bool:
            raise ValueError('invalid curator decision')
        k,y=event['key'],event['topic_id']
        if k not in known or type(y) is not str or y not in src['topics'] or (k,y) in seen:
            raise ValueError('unknown or repeated key/topic decision')
        r=known[k]
        if r['status']!='provisional_review' or y not in {q['topic_id'] for q in r['suggestions']}:
            raise ValueError('official and unproposed topic edges cannot be modified')
        if event['approved']:
            edges.append({'key':k,'title':text(r['title']),'topic_id':y,'topic':src['topics'][y],'relation':'curator_approved_local'})
        seen.add((k,y))
    return {'snapshot_sha256':sha(stable(src)),'review_sha256':sha(stable(items)),
            'edges':sorted(edges,key=lambda e:(e['key'],e['topic_id']))}
def train(src):
    ns=graph(src);s=split(ns);tr,dev,te=(s[k] for k in ('train','development','test'))
    candidates={k:fit(tr,k) for k in ('word','both')}
    d={k:eval_rows(dev,lambda title:[x[0] for x in ranked(v,title)]) for k,v in candidates.items()}
    kind=max(d,key=lambda k:(d[k]['top3_hit'],d[k]['top1_hit'],k=='word'))
    w=fit(tr+dev,kind);w['snapshot_sha256']=sha(stable(src))
    label={'model':eval_rows(te,lambda title:[x[0] for x in ranked(w,title)]),
           'popular':eval_rows(te,lambda title:popularity(w)),
           'keyword':eval_rows(te,lambda title:keyword(src['topics'],w,title))}
    e=dict(source_sha256=w['snapshot_sha256'],test_sha256=sha(stable(te)),model_kind=kind,development=d,holdout=label,
           partitions={k:{'rows':len(v),'families':sorted({family(x['code']) for x in v})} for k,v in s.items()},
           total_nodes=len(ns),topic_edges=sum(len(x['topics']) for x in ns.values()),topics=len(src['topics']))
    first=next(x for x in te if any(k in x['topics'] for k,_,_ in ranked(w,x['title'])))
    known=next(x for x in tr if x['topics'])
    ex=[{'key':'unmapped-draft','title':first['title']},{'key':'known-confirmed','title':known['title'],'code':known['code']}]
    reviewed=review(src,w,ex)
    approved=[{'key':reviewed[0]['key'],'topic_id':next(q['topic_id'] for q in reviewed[0]['suggestions'] if q['topic_id'] in first['topics']),'approved':True}]
    return {'weights':w,'evaluation':e,'example':ex,'example-result':reviewed,'approval-example':approved,'approval-result':export_review(src,reviewed,approved)}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--graph',type=Path,default=HOME/'wdi-topic-snapshot.json')
    s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('train');q.add_argument('output',type=Path)
    q=s.add_parser('show');q.add_argument('code')
    q=s.add_parser('topic');q.add_argument('id')
    q=s.add_parser('find');q.add_argument('title');q.add_argument('--limit',type=int,default=10)
    q=s.add_parser('export-review');q.add_argument('review');q.add_argument('decisions');q.add_argument('out',type=Path)
    q=s.add_parser('review');q.add_argument('items');q.add_argument('--weights',default=HOME/'verified-run/weights.json')
    a=p.parse_args()
    try:
        d=read(a.graph)
        if a.cmd=='train':
            q=train(d);a.output.mkdir()
            for k,v in q.items():(a.output/(k+'.json')).write_bytes(stable(v))
            return
        if a.cmd=='export-review':
            out=export_review(d,read(a.review),read(a.decisions))
            with a.out.open('xb') as f:f.write(stable(out))
            return
        if a.cmd=='show':v=show(d,a.code)
        elif a.cmd=='topic':v=by_topic(d,a.id)
        elif a.cmd=='find':v=search(d,a.title,a.limit)
        else:v=review(d,read(a.weights),read(a.items))
        sys.stdout.write(stable(v).decode())
    except (OSError,TypeError,ValueError,KeyError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
