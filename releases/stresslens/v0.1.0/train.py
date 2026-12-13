"""Train StressLens with the exact published CMU dictionary."""
import argparse,collections,hashlib,json,math,pathlib,re,urllib.request
import stresslens as s
PIN='74790861f652b15e4ac49015a90074ad62a27690'
SHA='81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22'
URL='https://raw.githubusercontent.com/cmusphinx/cmudict/'+PIN+'/cmudict.dict'
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=80) as f:return f.read(12*1024*1024+1)
def normalize(p):
    return tuple(v[:-1] if v[-1:] in '012' else v for v in p)
def stress(p):
    nuclei=[v for v in p if v[-1:] in '012' and v[:-1] in s.VOWELS]
    idx=[i for i,v in enumerate(nuclei) if v[-1]=='1']
    return idx[0] if len(idx)==1 else None
def stem(word):
    for ending in ('ingly','ations','ation','ities','ness','ments','ment','ings','ing','ers','est','ed','ly','es','s'):
        if word.endswith(ending) and len(word)-len(ending)>=4:
            return word[:-len(ending)]
    return word
def extract(data):
    if sha(data)!=SHA:raise ValueError('dictionary SHA does not match the known public snapshot')
    variants=collections.defaultdict(set); filtered=0
    for line in data.decode('utf-8').splitlines():
        body=line.split('#',1)[0].split()
        if not body:continue
        mo=re.fullmatch(r'([a-z]+)(?:\([2-9][0-9]*\))?',body[0])
        if not mo: filtered+=1;continue
        p=tuple(body[1:])
        if not p:continue
        try:s.phones(list(normalize(p)))
        except ValueError:filtered+=1;continue
        i=stress(p)
        if i is None:filtered+=1;continue
        variants[mo.group(1)].add((normalize(p),i,p))
    byphon=collections.defaultdict(list); sample={}
    for w,ls in sorted(variants.items()):
        if len({(x,i) for x,i,_ in ls})!=1:continue
        seq,i,original=min(ls)
        byphon[seq].append((w,i));sample[w]=(seq,i,original)
    purged=set()
    retained=[]
    for seq, words in sorted(byphon.items()):
        if len({i for _,i in words})!=1:
            purged.add(seq);continue
        retained.append((seq,words))
    parent={}
    def root(x):
        parent.setdefault(x,x)
        while parent[x]!=x:
            parent[x]=parent[parent[x]]
            x=parent[x]
        return x
    def union(a,b):
        a,b=root(a),root(b)
        if a!=b:parent[max(a,b)]=min(a,b)
    for _,ws in retained:
        names=[stem(w) for w,_ in ws]
        for n in names:union(n,names[0])
    groups={k:[] for k in ('train','dev','test')}; assignment={}
    for seq,ws in retained:
        y=ws[0][1];g=root(stem(ws[0][0]))
        bucket=int(sha(('stresslens-stem-v1:'+g).encode())[:8],16)%100
        role='train' if bucket<72 else 'dev' if bucket<86 else 'test'
        groups[role].append((seq,y,g));assignment[seq]=role
    return groups,sample,assignment,len(purged),filtered
def fit(data):
    sets,samples,roles,nconf,nfiltered=extract(data)
    counts=collections.defaultdict(lambda:[0,0]);slot=collections.Counter()
    totals=[0,0]
    for x,target,_ in sets['train']:
        f=s.features(x);slot[(len(f),target)]+=1
        for i,fs in enumerate(f):
            y=int(i==target);totals[y]+=1
            for k in fs:counts[k][y]+=1
    ratio=totals[1]/sum(totals);fits={}
    for k,(a,b) in sorted(counts.items()):
        if a+b<18:continue
        prob=(b+18*ratio)/(a+b+18)
        value=math.log(prob/(1-prob))-math.log(ratio/(1-ratio))
        fits[k]=round(max(-7,min(7,value)),10)
    base={str(n):max(range(n),key=lambda i:(slot[n,i],-i)) for n in range(2,6)}
    candidates=[[1.1,1,.65,.23,.23,.23,.23,.18,.16,.19,.20],
                [1.05,.8,.85,.23,.3,.36,.36,.22,.23,.28,.3],
                [1.2,1,.65,.1,.14,.18,.27,.10,.10,.16,.12],
                [1.0,.85,1.05,.34,.34,.38,.38,.31,.28,.32,.36]]
    def evaluate(rows,m):
        a=b=top2=0;by=collections.defaultdict(lambda: {'rows':0,'correct':0,'baseline_correct':0})
        for f,y in rows:
            order,_=s.ordering(m,f);correct=order[0]==y;base=m['baseline'][str(len(f))]==y
            a+=correct;b+=base;top2+=y in order[:2]
            acc=by[str(len(f))];acc['rows']+=1;acc['correct']+=correct;acc['baseline_correct']+=base
        return {'records':len(rows),'correct':a,'baseline_correct':b,'top2':top2,'by_syllable_count':by}
    ready=lambda k:[(s.features(x),y) for x,y,_ in sets[k]]
    val=ready('dev');choices=[]
    common={'schema':'stresslens.arpabet.v1','attribution':s.CREDIT,'training_data_revision':PIN,'scores':fits,'baseline':base}
    for f in candidates:choices.append(evaluate(val,dict(common,scales=f)))
    i=max(range(len(choices)),key=lambda a:(choices[a]['correct'],-a));m=s.validate(dict(common,scales=candidates[i]))
    for a,b in (('train','dev'),('train','test'),('dev','test')):
        assert {g for x,y,g in sets[a]}.isdisjoint({g for x,y,g in sets[b]})
        assert {x for x,y,g in sets[a]}.isdisjoint({x for x,y,g in sets[b]})
    test=evaluate(ready('test'),m)
    stat={'dataset_sha256':SHA,'upstream_revision':PIN,'excluded_ambiguous_phone_sequences':nconf,
          'excluded_other_dictionary_lines':nfiltered,'splits':{k:{'records':len(v),'families':len({g for _,_,g in v}),'sha256':sha(canonical(v))} for k,v in sets.items()},
          'validation_grid':choices,'selected_index':i,'heldout':test,'feature_count':len(fits)}
    words=['banana','computer','tomato','dictionary','important','education','photograph','fortunate','adventure','another','elephant','internet','wonderful','afternoon','information']
    entries=[]
    for w in words:
        if w not in samples:continue
        x,y,p=samples[w]
        if x not in roles:continue
        entries.append({'word':w,'primary_syllable':y+1,'pronunciation':list(p),'dataset_partition':roles[x]})
    practice={'schema':'stresslens.practice.v1','items':entries}
    word=next(x for x in entries if x['word']=='banana')
    req={'phones':list(normalize(word['pronunciation']))}
    return {'weights.json':m,'evaluation.json':stat,'example.json':req,'example-result.json':s.predict(m,req),
            'practice.json':practice,'quiz-result.json':s.course(practice),'check-result.json':s.grade(practice,word['word'],2)}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for k,v in fit(fetch()).items():
        (a.output/k).write_bytes(canonical(v))
if __name__=='__main__':main()
