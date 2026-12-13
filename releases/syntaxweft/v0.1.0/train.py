"""Reproduce SyntaxWeft with pinned authentic EWT splits (stdlib only)."""
import argparse, base64, collections, gzip, hashlib, json, pathlib, urllib.request, unicodedata, math
import syntaxweft as s
COMMIT='c5baffde1e106bcd828c520109eb905bfc3ac06f'
PIN={'train':'6fe5692f2e02198262483daba0626efe346dd19f0ce6c3ee7728b08af9b90a9c','dev':'de507882611c54f19934f9a65d654b37f55a5c315da1794b9f13348b28b39c12','test':'b837531faddd54f5c89cf5259cfe5306b075556a9ff19b2271393df29c6b02f8'}

def source(split):
    name='en_ewt-ud-'+split+'.conllu'
    url='https://raw.githubusercontent.com/UniversalDependencies/UD_English-EWT/'+COMMIT+'/'+name
    with urllib.request.urlopen(url,timeout=120) as f:
        data=f.read(s.LIMIT+1)
    if hashlib.sha256(data).hexdigest()!=PIN[split]: raise ValueError('input digest mismatch: '+split)
    return data

def experiment(fetch=source):
    n=len(s.TAGS)
    tags={v:i for i,v in enumerate(s.TAGS)}
    train=[{} for _ in range(7)]; prior=[0]*n; trans=[[0]*n for _ in range(n+1)]
    datasets={}
    audits={}
    for split in PIN:
        raw=fetch(split)
        report,seq=s.audit(raw)
        if report['issues']: raise ValueError(split+': '+repr(report['issues'][:12]))
        audits[split]={'sha256':PIN[split],'sentences':report['sentences'],'tokens':report['word_tokens']}
        datasets[split]=(raw,seq)
    def rows(split):
        for seq in datasets[split][1]:
            t=[w for w,_ in seq]
            yield [s.features(t,i) for i in range(len(t))],[tags[p] for _,p in seq]
    for row,y in rows('train'):
        prev=n
        for factors,j in zip(row,y):
            prior[j]+=1; trans[prev][j]+=1; prev=j
            for k,(d,f) in enumerate(zip(train,factors)):
                if f not in d: d[f]=[0]*n
                d[f][j]+=1
    shortlist=lambda d,k:dict(sorted(d.items(),key=lambda kv:(-sum(kv[1]),kv[0]))[:k])
    emissions={}
    for d,k in zip(train,[3000,1000,1000,450,200,300,300]): emissions.update(shortlist(d,k))
    model={'schema':'syntaxweft.pos.v1','attribution':'Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC','license':'CC-BY-SA-4.0','tags':list(s.TAGS),'prior':prior,'trans':trans,'emissions':emissions,'lexicon':{k:v for k,v in shortlist(train[0],3000).items()}}
    def assess(data,base=False):
        decode=s.decoder(model)
        cm=[[0]*n for _ in range(n)]
        for x,y in data:
            for a,b in zip(y,decode(x,base)): cm[a][b]+=1
        match=sum(cm[i][i] for i in range(n)); total=sum(map(sum,cm)); f=[]
        for i in range(n):
            denom=sum(cm[i])+sum(r[i] for r in cm)
            if sum(cm[i]): f.append(2*cm[i][i]/denom)
        return {'correct':match,'tokens':total,'accuracy':round(match/total,8),'macro_f1':round(sum(f)/len(f),8),'confusion_rows_gold':cm}
    grid=[[w,.45,.8,.3,.85,.28,.28,t] for w,t in [(1.7,.3),(2.2,.3),(2.2,.55),(2.6,.45)]]
    dev=list(rows('dev')); search=[]
    for scales in grid:
        model['scales']=scales; search.append(assess(dev))
    selected=max(range(len(grid)),key=lambda i:(search[i]['accuracy'],-i))
    model['scales']=grid[selected]
    test=list(rows('test'))
    evaluation={'splits':audits,'tags':list(s.TAGS),'tuning_grid':grid,'tuning_metrics':search,'selected_grid_index':selected,'heldout':{'tagger':assess(test),'word_majority':assess(test,True)}}
    # Redistribute only an upstream sentence with no personal names, contacts, or email content.
    raw=datasets['test'][0].decode().split('\n\n')
    for block in raw:
        pairs=[f.split('\t') for f in block.splitlines() if f and not f.startswith('#')]
        words=[f[1] for f in pairs if s.WORD_ID.fullmatch(f[0])]
        if 4<=len(words)<=9 and all(f[3] not in ('PROPN','NUM','X','SYM') for f in pairs) and all(w.isalpha() or w in ('.','!','?') for w in words):
            corpus='\n'.join(f for f in block.splitlines() if f and not f.startswith('#'))+'\n\n'
            break
    request={'tokens':words}
    return {'weights.json':model,'evaluation.json':evaluation,'example.json':request,'example-result.json':s.predict(model,request),'example.conllu':corpus}
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=pathlib.Path); a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for key,val in experiment().items():
        data=(val if isinstance(val,str) else json.dumps(val,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode('utf-8')
        if key=='weights.json': key+='.gz'; data=gzip.compress(data,mtime=0)
        (a.output/key).write_bytes(data)
if __name__=='__main__': main()
