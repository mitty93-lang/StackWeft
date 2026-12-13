"""Fit an offline three-language text checker from genuine UD treebank sentences."""
import argparse,collections,concurrent.futures,csv,hashlib,io,json,math,pathlib,re,urllib.request
import localelens as m

PINS={"es":["Spanish","7a746870bae10db79821752c30a876b2dc0ae6a9"],"fr":["French","b40dc639c6eff162075d1e576d59fa8506c5a402"],"pt":["Portuguese","f8a0b62a7aa4990576bf123f259ffb4df25e5e69"]}
SHA={"es:dev":"ed6649252cdd6367efe864b242bae4d42a39912275158f94c7603816ce4cdcad","es:test":"01c1339f831d17fc761455963c1a65d0b228437d34becbc9c1c295db00bef4fb","es:train":"d297ab73c5dc9e6a98d27e6a4e9efe68339a748ecf83b935d620afcea9ee5fc0","fr:dev":"e3e351618331fe2848be11dcd72c7c3bb5ab64957026ece704af5ff712234732","fr:test":"a75470b1faa49e39c38a85e68bdb444fcd82a08b1600e58975b7ee52091ff8df","fr:train":"1f34be40a4c21a7576c30010398a1b52c88e6b15654ba900bd334b406eaa7ba4","pt:dev":"0d3b6c8518ad727a26476eb682f58d5dc2bbda0307270d2a7691eb6463a074e6","pt:test":"0572d50de07593d662f7a1ff49490c7c3722612acac1d5c50916deb3d7b02a31","pt:train":"c28bdc7ff8ddf03cba586062be0b041308da36bd82c321b437564d2b6c8664bb"}
SPLITS=('train','dev','test')
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch(item):
    lang,fold=item
    name,commit=PINS[lang]
    url=f'https://raw.githubusercontent.com/UniversalDependencies/UD_{name}-GSD/{commit}/{lang}_gsd-ud-{fold}.conllu'
    with urllib.request.urlopen(url,timeout=90) as f:b=f.read(24*1024*1024+1)
    if len(b)>24*1024*1024 or SHA and sha(b)!=SHA[lang+':'+fold]:
        raise ValueError('source bytes failed digest check: '+lang+':'+fold)
    return lang,fold,b
def partition(data):
    rows={k:[] for k in SPLITS}; labels=collections.defaultdict(set); dg={}
    for lang,fold,b in data:
        dg[lang+':'+fold]=sha(b)
        sent_id=None
        for line in b.decode('utf-8').splitlines():
            if line.startswith('# sent_id = '):sent_id=line.removeprefix('# sent_id = ')
            if not line.startswith('# text = '):continue
            raw=line.removeprefix('# text = ')
            tok=m.tokens(raw); nx=' '.join(tok)
            if not 16<=sum(map(len,tok)) or len(raw)>4096:continue
            rows[fold].append((nx,raw,lang,sent_id));labels[nx].add(lang)
    ambiguous={x for x,v in labels.items() if len(v)>1}
    seen=set(ambiguous);filtered={};removed={}
    for fold in ('test','dev','train'):
        a=[]
        for row in sorted(rows[fold]):
            if row[0] in seen:continue
            seen.add(row[0]);a.append(row)
        filtered[fold]=a;removed[fold]=len(rows[fold])-len(a)
    return filtered,dg,removed,len(ambiguous)
def learn(data):
    parts,digests,removed,ambiguous=partition(data)
    counts=collections.defaultdict(lambda:[0,0,0]); sizes=[0,0,0]; pos={k:i for i,k in enumerate(m.LANGS)}
    cache={}
    def prepared(fold):
        if fold in cache:return cache[fold]
        out=[]
        for nx,raw,lang,sentid in parts[fold]:
            tok=nx.split()
            out.append((tok,m.features(tok),pos[lang],raw,sentid))
        cache[fold]=out;return out
    for tok,fe,y,_,__ in prepared('train'):
        sizes[y]+=1
        for k in fe:counts[k][y]+=1
    # Limit released feature memory; normalize class frequency before combining independent evidence.
    keep=sorted(counts,key=lambda q:(-sum(counts[q]),q))[:2100]
    weights={}
    for k in keep:
        cc=counts[k]
        p=(sum(cc)+3)/(sum(sizes)+6)
        vals=[math.log((cc[i]+24*p)/(sizes[i]+24)) for i in range(3)]
        mean=sum(vals)/3
        weights[k]=[round(v-mean,9) for v in vals]
    out={'schema':'localelens.romance.v1','attribution':m.ATTR,'labels':list(m.LANGS),'features':weights,'review_threshold':.60}
    def evaluate(group):
        a=[]
        for tok,fe,y,_,__ in prepared(group):
            pred,confidence,n=m.label(out,tok,fe)
            a.append((pred,confidence,n,y,m.baseline(tok)))
        return a
    dev=evaluate('dev')
    thresholds=[.48,.55,.62,.70,.78,.85]
    def stats(a,t):
        n=sum(conf>=t and v>=10 for _,conf,v,_,__ in a)
        c=sum(conf>=t and v>=10 and p==y for p,conf,v,y,_ in a)
        return {'threshold':t,'accepted':n,'accepted_correct':c,'accepted_accuracy':round(c/n,8) if n else None}
    tune=[stats(dev,t) for t in thresholds]
    possible=[x for x in tune if x['accepted_accuracy'] is not None and x['accepted_accuracy']>=.96]
    selected=max(possible,key=lambda x:x['accepted'],default=max(tune,key=lambda x:((x['accepted_accuracy'] or 0),x['accepted'])))
    out['review_threshold']=selected['threshold'];out=m.validate(out)
    test=evaluate('test')
    cm=[[0]*3 for _ in range(3)]; bm=[[0]*3 for _ in range(3)]
    for p,c,n,y,b in test:cm[y][p]+=1;bm[y][b]+=1
    record={'source_digests':digests,'filtered_rows_by_fold':removed,'ambiguous_texts':ambiguous,
            'splits':{k:{'rows':len(v),'labels':dict(collections.Counter(x[2] for x in v)),
                         'normalized_text_id_sha256':sha(canonical(sorted([sha(x[0].encode()),x[2]] for x in v)))} for k,v in parts.items()},
            'development_review_grid':tune,'raw':{'test':len(test),'model_correct':sum(r[i] for i,r in enumerate(cm)),
            'baseline_correct':sum(r[i] for i,r in enumerate(bm)),'model_confusion':cm,'baseline_confusion':bm},'review':stats(test,selected['threshold'])}
    examples=[]
    for lang in m.LANGS:
        candidates=[]
        for tok,ft,y,raw,sid in prepared('test'):
            if y!=pos[lang] or not 4<=len(tok)<=9 or not 16<=len(raw)<=57 or '@' in raw or any(c.isdigit() for c in raw):
                continue
            # Retain brief common expressions, without special characters or interior capitalization.
            if len(re.findall(r'[A-ZÀ-Þ]',raw[1:])) or not re.fullmatch(r'[\w ,;.!?¿¡À-ÿ-]+',raw,re.UNICODE):
                continue
            ans=m.predict(out,raw)
            if ans['suggested_language']==lang and not ans['review_reasons']:
                candidates.append((len(raw),raw,sid))
        if not candidates:raise ValueError('no short qualified actual test example for '+lang)
        _,phrase,sid=min(candidates)
        examples.append((lang,phrase,sid))
    output=io.StringIO(); wr=csv.writer(output,lineterminator='\n');wr.writerow(('id','locale','text'))
    for i,(lang,txt,_) in enumerate(examples,1):wr.writerow((f'example-{i}',lang,txt))
    wrong={'es':'pt','pt':'fr','fr':'es'}
    wr.writerow(('review-demo',wrong[examples[0][0]],examples[0][1]))
    req={'text':examples[0][1]}
    return {'weights.json':out,'evaluation.json':record,'example.csv':output.getvalue(),'example-audit.json':m.audit(out,output.getvalue()),
            'example.json':req,'example-result.json':m.predict(out,req['text']),
            'example-attribution.json':{'actual_examples':[{'language':lang,'sent_id':sid,'upstream_revision':PINS[lang][1]} for lang,_,sid in examples],'review_demo':'Reuses the first real sentence with a deliberately different declared locale.'}}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    with concurrent.futures.ThreadPoolExecutor(9) as pool: data=list(pool.map(fetch,[(lang,k) for lang in m.LANGS for k in SPLITS]))
    a.output.mkdir(parents=True,exist_ok=True)
    for k,v in learn(data).items():(a.output/k).write_bytes(v.encode() if isinstance(v,str) else canonical(v))
if __name__=='__main__':main()
