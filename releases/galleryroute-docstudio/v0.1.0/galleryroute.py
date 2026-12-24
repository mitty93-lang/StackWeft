"""Route original local documentation drafts to archived technical gallery sections."""
import argparse,ast,hashlib,json,math,re
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
OWNER='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='397adf6dd34f833aa0ac2ec0ac39722cab4fcdf32be18a6dfdd54aab02ff42ab'
COMMIT='f159b78dc59f250cdde8fe391a21f0bc871960ad'
ROOT=Path(__file__).resolve().parent
TOKEN=re.compile(r'[a-z][a-z0-9_]{2,29}')
KEY=re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')
STOP=set('that this with from using which these their have learn scikit example shows given demonstrate used when than will what your with more can see data also such they are the and for our one not each'.split())
def pack(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(pack(x)).hexdigest()
def once(p,x):
    with Path(p).open('xb') as f:f.write(pack(x))
def pairs(x):
    d={}
    for k,v in x:
        if k in d:raise ValueError('duplicate JSON field')
        d[k]=v
    return d
def read(p):
    with Path(p).open('rb') as f:b=f.read(2_000_001)
    if len(b)>2_000_000:raise ValueError('input exceeds 2 MB')
    return json.loads(b,object_pairs_hook=pairs)
def clean(x):
    x=re.sub(r'https?://\S+',' ',x)
    x=re.sub(r'(?m)^\s*\.\. .*$',' ',x)
    return [w for w in TOKEN.findall(x.casefold()) if w not in STOP and not w.startswith('plot_')]
def title(doc):
    lines=[x.strip() for x in doc.splitlines()]
    for i in range(len(lines)-1):
        x,n=lines[i:i+2]
        if x and not x.startswith(('.',':')) and re.fullmatch(r'[=\-]{3,}',n):return x
    return next((x for x in lines if x and not x.startswith(('.',':','='))), '')
def source(a):
    if hashlib.sha256(Path(a).read_bytes()).hexdigest()!=PIN:raise ValueError('source SHA-256 mismatch')
    all_rows=[];raw_count=0
    with ZipFile(a) as z:
        for name in sorted(z.namelist()):
            x=PurePosixPath(name).parts
            if len(x)!=4 or x[1]!='examples' or not x[3].startswith('plot_') or not x[3].endswith('.py'):
                continue
            raw_count+=1
            prose=ast.get_docstring(ast.parse(z.read(name).decode('utf-8'),filename=name),clean=True)
            if not prose:continue
            t=title(prose);toks=clean(prose)[:380];head=clean(t)
            if len(toks)<12 or not head:continue
            all_rows.append((x[2],x[3],head,toks))
    counts=Counter(x[0] for x in all_rows);dup=Counter(tuple(x[2]) for x in all_rows)
    chosen=[x for x in all_rows if counts[x[0]]>=14 and dup[tuple(x[2])]==1]
    bins=defaultdict(list)
    for c,p,t,d in chosen:bins[c].append((c,p,t,d))
    tr=[];dv=[];te=[]
    for c,h in sorted(bins.items()):
        h.sort(key=lambda r:sha(['galleryroute/v1',r[0],r[1],r[2]]))
        if len(h)<12:continue
        t=len(h)//4;v=len(h)//5
        te+=h[:t];dv+=h[t:t+v];tr+=h[t+v:]
    return tr,dv,te,{'plot_files':raw_count,'prose_rows':len(all_rows),'exact_title_duplicates':sum(v for v in dup.values() if v>1)}
def fit(rows,style):
    series=[(c,set(t if style=='title' else t+d)) for c,p,t,d in rows]
    df=Counter(k for c,v in series for k in v)
    idf={k:round(math.log((len(rows)+1)/(v+1))+1,8) for k,v in sorted(df.items()) if v>=2 and v<=.85*len(rows)}
    samples=defaultdict(Counter);counts=Counter()
    for c,v in series:
        counts[c]+=1
        for k in v:
            if k in idf:samples[c][k]+=1
    table={}
    for c,n in counts.items():
        table[c]={k:round(v*idf[k]/(n+2),8) for k,v in samples[c].items()}
    return {'creator':OWNER,'schema':'galleryroute-v1','source_sha256':PIN,'source_commit':COMMIT,'style':style,
            'idf':idf,'profiles':table,'class_counts':dict(counts)}
def rank(w,t,d):
    text=t if w['style']=='title' else t+d
    matched=sorted(set(text)&set(w['idf']))
    scored={}
    for c,p in w['profiles'].items():
        a=sum(w['idf'][k]**2 for k in matched)
        q=sum(x*x for x in p.values())
        scored[c]=sum(w['idf'][k]*p.get(k,0) for k in matched)/max(1e-10,math.sqrt(a*q))
    r=sorted(scored,key=lambda k:(-scored[k],k))
    return r,round(scored[r[0]]-scored[r[1]],8),matched
def metrics(w,rows,maj=False):
    pairs=[([min(w['class_counts'],key=lambda x:(-w['class_counts'][x],x))] if maj else rank(w,t,d)[0],c) for c,p,t,d in rows]
    return {'rows':len(pairs),'top1':sum(x[0]==y for x,y in pairs),'top3':sum(y in x[:3] for x,y in pairs)}
def valid(w):
    if not isinstance(w,dict) or w.get('schema')!='galleryroute-v1' or w.get('creator')!=OWNER or w.get('source_sha256')!=PIN or w.get('source_commit')!=COMMIT:
        raise ValueError('unexpected model identity')
    if w['style'] not in ('title','prose') or set(w['profiles'])!=set(w['class_counts']) or len(w['profiles'])<2 or not 0<=w['margin']<=1:
        raise ValueError('invalid trained contract')
    for c,p in w['profiles'].items():
        if not c.isascii() or not re.fullmatch(r'[a-z][a-z_]+',c) or not set(p)<=set(w['idf']):raise ValueError('invalid gallery section')
        if any(type(x) not in (float,int) or not 0<=x<=20 for x in p.values()):raise ValueError('invalid trained coefficients')
    if any(type(x) not in (float,int) or not 0<x<=20 for x in w['idf'].values()):raise ValueError('invalid vocabulary weights')
def review(w,doc):
    valid(w)
    if type(doc) is not dict or set(doc)!={'drafts'} or type(doc['drafts']) is not list or not 1<=len(doc['drafts'])<=300:
        raise ValueError('expected 1 to 300 local drafts')
    got=set();out=[]
    for r in doc['drafts']:
        if type(r) is not dict or set(r)!={'id','title','summary'}:raise ValueError('expected exact draft fields')
        i,t,d=r['id'],r['title'],r['summary']
        if type(i) is not str or not KEY.fullmatch(i) or i in got:raise ValueError('invalid or duplicate draft ID')
        if type(t) is not str or not 1<=len(t)<=500 or type(d) is not str or len(d)>5000:raise ValueError('invalid draft length')
        got.add(i);tops,g,v=rank(w,clean(t),clean(d)[:380])
        shown=len(v)>=2 and g>=w['margin']
        out.append({'id':i,'input_sha256':sha(r),'status':'suggestions_for_review' if shown else 'manual_review',
                    'candidates':[{'section':c,'source':f'https://github.com/scikit-learn/scikit-learn/tree/{COMMIT}/examples/{c}'} for c in tops[:3]] if shown else [],
                    'known_terms':len(v),'rank_margin':g})
    return {'schema':'galleryroute-review-v1','batch_sha256':sha(doc),'model_sha256':sha(w),'drafts':out}
def export(w,doc,observed,picks):
    if review(w,doc)!=observed:raise ValueError('review does not match batch and model')
    by={x['id']:x for x in observed['drafts']}
    if type(picks) is not dict or not picks or not set(picks)<=set(by):raise ValueError('decision must refer to a known draft')
    out=[]
    for i,c in sorted(picks.items()):
        if type(c) is not str or c not in w['profiles']:raise ValueError('section not in verified gallery schema')
        out.append({'id':i,'chosen_section':c,'is_override':c not in {q['section'] for q in by[i]['candidates']},
                    'source':f'https://github.com/scikit-learn/scikit-learn/tree/{COMMIT}/examples/{c}'})
    return {'schema':'galleryroute-decisions-v1','review_sha256':sha(observed),'unassigned_ids':sorted(set(by)-set(picks)),'assigned':out}
def train(a,out):
    tr,dv,te,notes=source(a);w=fit(tr,'prose');b=fit(tr,'title')
    opt=[]
    ranked=[(rank(w,t,d),c) for c,p,t,d in dv]
    for v in (0,.01,.025,.05,.08):
        evals=[r[0][0]==c for r,c in ranked if len(r[2])>=2 and r[1]>=v]
        if len(evals)>=len(dv)//2:opt.append((sum(evals)/len(evals),len(evals),-v))
    w['margin']=-max(opt)[2]
    g=[(rank(w,t,d),c) for c,p,t,d in te]
    selections=[z[0][0]==c for z,c in g if len(z[2])>=2 and z[1]>=w['margin']]
    ev={'source_sha256':PIN,'source_commit':COMMIT,'intake':notes,'sections':sorted(w['profiles']),
        'cohorts':{'fit':len(tr),'dev':len(dv),'holdout':len(te)},'holdout_sha256':sha(sorted((c,p) for c,p,t,d in te)),
        'development':metrics(w,dv),'gate_margin':w['margin'],'heldout':{'prose':metrics(w,te),'title':metrics(b,te),
          'majority':metrics(w,te,True),'review_gate':{'rows':len(selections),'correct_first':sum(selections)}}}
    sample=[next(x for x in te if x[0]==c) for c in sorted(w['profiles'])[:4]]
    # Examples use a handful of original title keywords, not republication of developer prose.
    doc={'drafts':[{'id':'reference-'+sha([c,p])[:12],'title':' '.join(t[:7]),'summary':''} for c,p,t,d in sample]}
    seen=review(w,doc);picks={doc['drafts'][i]['id']:sample[i][0] for i in range(2)}
    out=Path(out);out.mkdir()
    for n,x in [('weights',w),('evaluation',ev),('example',doc),('example-result',seen),('example-choices',picks),
                ('example-decisions',export(w,doc,seen,picks))]:once(out/(n+'.json'),x)
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='op',required=True)
    t=s.add_parser('train');t.add_argument('source');t.add_argument('out')
    for k in ('review','export'):
        a=s.add_parser(k);a.add_argument('batch')
        if k=='export':a.add_argument('review');a.add_argument('picks')
        a.add_argument('--out');a.add_argument('--weights',default=ROOT/'verified-run/weights.json')
    a=p.parse_args()
    try:
        if a.op=='train':train(a.source,a.out);return
        w=read(a.weights);x=read(a.batch)
        v=review(w,x) if a.op=='review' else export(w,x,read(a.review),read(a.picks))
        if a.out:once(a.out,v)
        print(pack(v).decode(),end='')
    except (OSError,ValueError,TypeError,KeyError) as e:p.exit(2,'galleryroute: '+str(e)+'\n')
if __name__=='__main__':main()
