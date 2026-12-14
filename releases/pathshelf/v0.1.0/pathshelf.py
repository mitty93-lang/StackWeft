"""Offline related-reading ranker from published aggregate article link counts."""
import argparse,collections,gzip,hashlib,io,json,math,sys,urllib.parse
from pathlib import Path
CREATOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PINS={'2025-01':'d2885ad06c76324d1dcb85a302acdcc26489b5e9a0dc7b053730e3c55decb364',
'2025-02':'6a0d482dc24ecc2dfb2f5e7619652382c485276c1a5166436933683b2caaf2aa',
'2025-03':'c4f1b68bec7e08d6928f23bb0ea7308ef5c0eba2f9c71be222bcfa2ef3782864'}
HOME=Path(__file__).resolve().parent
def stable(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def title(x):
    if type(x) is not str or not 1<=len(x)<=255 or not x.isprintable() or x.strip() in ('','.','..'):raise ValueError('invalid title')
    return x.replace(' ','_')
def read(p):
    def hook(a):
        d={}
        for k,v in a:
            if k in d:raise ValueError('repeated JSON field')
            d[k]=v
        return d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=hook)
def archive(path,pin):
    data=path.read_bytes()
    if sha(data)!=pin:raise ValueError('source checksum mismatch '+path.name)
    edges=collections.defaultdict(collections.Counter)
    count=0
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as f:
        for row in f:
            a,b,kind,n=row.decode().rstrip('\n').split('\t')
            count+=1
            if kind=='link' and len(a)<=255 and len(b)<=255 and a.isprintable() and b.isprintable() and a!=b:
                n=int(n)
                if n<10:raise ValueError('encountered under-threshold count')
                edges[a][b]+=n
    return edges,count
def top(x,n):
    return sorted(x,key=lambda k:(-x[k],k))[:n]
def global_count(edges):
    counts=collections.Counter()
    for x in edges.values():counts.update(x)
    return counts
def fit(edges,eligible,global_share,profile='pooled'):
    gp=global_count(edges)
    g={p:gp[p] for p in top(gp,20)}
    return {'creator':CREATOR,'schema':'pathshelf-monthly-links-v1','locale':'ms','profile':profile,'global_share':global_share,'global':g,
            'paths':{p:{q:edges[p][q] for q in top(edges[p],14)} for p in eligible if p in edges}}
def rank(w,origin,amount=5,method='model'):
    if type(w) is not dict or w.get('creator')!=CREATOR or w.get('schema')!='pathshelf-monthly-links-v1':raise ValueError('invalid ranker')
    if type(amount) is not int or not 1<=amount<=10:raise ValueError('invalid recommendation count')
    p=title(origin)
    if p not in w['paths']:return []
    x=w['paths'][p];g=w['global'];t=sum(x.values());z=sum(g.values());alpha=w['global_share']
    if method=='popular':return top({q:n for q,n in g.items() if q!=p},amount)
    if method=='local':return top({q:n for q,n in x.items() if q!=p},amount)
    d={q:(1-alpha)*x.get(q,0)/t+alpha*g.get(q,0)/z for q in set(x)|set(g) if q!=p}
    return top(d,amount)
def propose(w,origin,amount=5):
    p=title(origin);recs=rank(w,p,amount)
    return {'origin':p,'profile':w['profile'],'requested_limit':amount,'status':'observed_context' if recs else 'unsupported_origin',
            'recommendations':[{'title':q,'source_link_count':w['paths'][p].get(q,0),'url':'https://ms.wikipedia.org/wiki/'+urllib.parse.quote(q,safe='')} for q in recs]}
def assemble(review,picks,weights):
    if type(review) is not dict or review.get('status')!='observed_context' or type(picks) is not list or not 1<=len(picks)<=10:raise ValueError('invalid review or picks')
    expected=propose(weights,review['origin'],review['requested_limit'])
    if review!=expected:raise ValueError('review does not match active ranker and profile')
    pool={x['title'] for x in review['recommendations']};seen=set()
    for p in picks:
        if type(p) is not str or p not in pool or p in seen:raise ValueError('unreviewed or duplicate title')
        seen.add(p)
    result={'origin':title(review['origin']),'profile':review['profile'],'ranker_sha256':sha(stable(weights)),'review_sha256':sha(stable(review)),'reader_tracking':False,
            'related_reading':[{'title':title(p),'url':'https://ms.wikipedia.org/wiki/'+urllib.parse.quote(p,safe='')} for p in picks]}
    return result
def metric(w,edges,origins,method):
    total=covered=h1=h5=0;active=0
    for o in origins:
        c=edges.get(o,{})
        if not c:continue
        active+=1;total+=sum(c.values())
        p=rank(w,o,5,method)
        if p:covered+=sum(c.values());h1+=c.get(p[0],0);h5+=sum(c.get(x,0) for x in p)
    return {'origins':active,'recorded_transitions':total,'covered_transitions':covered,'top1_weighted_hits':h1,'top5_weighted_hits':h5}
def train(directory):
    source=[archive(directory/f'clickstream-mswiki-{m}.tsv.gz',v) for m,v in PINS.items()]
    jan,feb,mar=[q[0] for q in source]
    eligible=top({k:sum(v.values()) for k,v in jan.items() if len(v)>=5},300)
    alphas=(0,.04,.10,.22)
    dev={str(a):metric(fit(jan,eligible,a),feb,eligible,'model') for a in alphas}
    chosen=max(alphas,key=lambda a:(dev[str(a)]['top5_weighted_hits'],-a))
    merged={p:collections.Counter(jan.get(p,{}))+collections.Counter(feb.get(p,{})) for p in jan.keys()|feb.keys()}
    w=fit(merged,eligible,chosen)
    h={k:metric(w,mar,eligible,k) for k in ('model','popular')}
    h['january_only']=metric(fit(jan,eligible,0),mar,eligible,'local')
    recent=fit(feb,eligible,0,'recent')
    h['february_only']=metric(recent,mar,eligible,'local')
    ev=dict(source_sha256=PINS,input_rows=[t[1] for t in source],eligible_origins=len(eligible),
            development=dev,selected_global_share=chosen,test=h,
            holdout_sha256=sha(stable({p:dict(mar.get(p,{})) for p in sorted(eligible)})))
    p=next(z for z in eligible if z in mar)
    ex={'origin':p,'limit':5};q=propose(w,p,5);ap=[r['title'] for r in q['recommendations'][:2]]
    return {'weights':w,'recent-weights':recent,'evaluation':ev,'example':ex,'example-result':q,'recent-result':propose(recent,p,5),'approval-example':ap,'approval-result':assemble(q,ap,w)}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('train');q.add_argument('directory',type=Path);q.add_argument('output',type=Path)
    q=s.add_parser('review');q.add_argument('request');q.add_argument('--weights',default=HOME/'verified-run/weights.json')
    q=s.add_parser('compare');q.add_argument('request')
    q=s.add_parser('assemble');q.add_argument('review');q.add_argument('picks');q.add_argument('output',type=Path);q.add_argument('--weights',default=HOME/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.cmd=='train':
            data=train(a.directory);a.output.mkdir()
            for k,v in data.items():(a.output/(k+'.json')).write_bytes(stable(v))
        elif a.cmd=='review':
            x=read(a.request);sys.stdout.write(stable(propose(read(a.weights),x['origin'],x['limit'])).decode())
        elif a.cmd=='compare':
            x=read(a.request); q={k:propose(read(HOME/'verified-run'/name),x['origin'],x['limit']) for k,name in [('pooled','weights.json'),('recent','recent-weights.json')]}
            sys.stdout.write(stable(q).decode())
        else:
            data=assemble(read(a.review),read(a.picks),read(a.weights))
            with a.output.open('xb') as f:f.write(stable(data))
    except (OSError,ValueError,TypeError,KeyError) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
