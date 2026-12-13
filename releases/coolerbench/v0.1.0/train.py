"""Fit CoolerBench on authentic UCI measured temperature cycles."""
import argparse,collections,csv,hashlib,io,json,math,pathlib,statistics,urllib.request,zipfile
import coolerbench as c
URL='https://archive.ics.uci.edu/static/public/447/condition+monitoring+of+hydraulic+systems.zip'
ZIP='24128aad2ee45eea7e6b63ebbd9992cdf25d0483a2cebefbfc13bc69079af1f2'
FILES={'profile.txt':'867987ca884b2f0fd607ad3918329eba887d095af2befa21122cea518eaa584a',
       'TS1.txt':'49cae5e9013d8e230698d95f53a98bb77fedfe3c86985b812cf701dcc9ef06d8',
       'TS2.txt':'34115a5b86886d83c0592c1ed259605634a8c83d3a051e97bf3e5790f1db58fa',
       'TS3.txt':'cc271852b4caad39a3b8f5c36d948b57f6cab761dad8b4c7bdd7cb7e99c0b980',
       'TS4.txt':'548b903f7cd4ea7f2497c0063bdda4bdf8793d55ff43a7d694b8cb835eaf2f55'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def dump(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=120) as f:return f.read(96*1024*1024+1)
def unpack(b):
    if sha(b)!=ZIP:raise ValueError('source ZIP not the pinned dataset snapshot')
    data={}
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        for n,h in FILES.items():
            a=z.read(n)
            if sha(a)!=h:raise ValueError('source member digest differs: '+n)
            data[n]=a.decode('ascii').splitlines()
    if any(len(x)!=2205 for x in data.values()):raise ValueError('unexpected number of source cycles')
    splits={'train':[],'dev':[],'test':[]};clean=0
    for i,annotation in enumerate(data['profile.txt']):
        cooler,valve,pump,accum,transient=map(int,annotation.split())
        if cooler not in c.CLASSES:raise ValueError('unknown cooler annotation')
        if transient:
            clean+=1;continue
        z=tuple(tuple(float(v) for v in data[f'TS{j}.txt'][i].split()) for j in range(1,5))
        vec=c.feature(z); group=f'{valve}/{pump}/{accum}'
        bucket=int(sha(('coolerbench-group-v1:'+group).encode())[:8],16)%10
        fold='test' if bucket in (0,1) else 'dev' if bucket in (2,3) else 'train'
        splits[fold].append((i+1,cooler,group,vec,z))
    original={k:len(v) for k,v in splits.items()}
    seen=set()
    for fold in ('test','dev','train'):
        keep=[]
        for row in splits[fold]:
            k=row[-1]
            if k in seen:continue
            seen.add(k);keep.append(row)
        splits[fold]=keep
        if set(x[1] for x in keep)!=set(c.CLASSES):raise ValueError('group partition did not contain all three classes')
    for x,y in (('train','test'),('train','dev'),('dev','test')):
        assert {r[2] for r in splits[x]}.isdisjoint(r[2] for r in splits[y])
    return splits,clean,{k:original[k]-len(v) for k,v in splits.items()}
def cholesky(a):
    result=[]
    for i in range(len(a)):
        row=[]
        for j in range(i):
            row.append((a[i][j]-sum(x*y for x,y in zip(row,result[j])))/result[j][j])
        row.append(math.sqrt(a[i][i]-sum(x*x for x in row)))
        result.append(row)
    return result
def fit(raw):
    s,ntrans,duplicates=unpack(raw)
    train=s['train'];v=[vec for _,_,_,vec,_ in train];N=len(c.FEATS); n=len(v)
    mean=[statistics.fmean(col) for col in zip(*v)]
    scale=[max(1e-7,statistics.pstdev(col)) for col in zip(*v)]
    z={label:[[(j-x)/q for j,x,q in zip(vec,mean,scale)] for _,y,_,vec,_ in train if y==label] for label in c.CLASSES}
    q=lambda a:[round(x,12) for x in a]
    def build(reg):
        coeff=[]
        for y in c.CLASSES:
            rows=z[y];m=[statistics.fmean(col) for col in zip(*rows)];n_y=len(rows)
            cov=[[math.fsum((x[i]-m[i])*(x[j]-m[j]) for x in rows)/(n_y-1) for j in range(N)] for i in range(N)]
            cov=[[(cov[i][j]+.02) if i==j else cov[i][j]*(1-reg) for j in range(N)] for i in range(N)]
            coeff.append(dict(mean=q(m),chol=[q(a) for a in cholesky(cov)],log_prior=round(math.log(n_y/n),12)))
        return c.validate({'schema':'coolerbench.qda.v1','attribution':c.ATTR,'features':list(c.FEATS),'labels':list(c.CLASSES),
                           'mean':q(mean),'scale':q(scale),'lower':[min(col) for col in zip(*v)],'upper':[max(col) for col in zip(*v)],
                           'params':coeff,'baseline':[round(statistics.fmean(row[3][1] for row in train if row[1]==y),12) for y in c.CLASSES],
                           'shrinkage':reg,'score_share_threshold':.70})
    def evalset(model,rows):
        cc=[[0]*3 for _ in range(3)];baseline=[[0]*3 for _ in range(3)];naccepted=correct_accepted=0
        for _,y,_,vec,_ in rows:
            pred=c.classify(model,vec);a=c.CLASSES.index(y)
            b=c.CLASSES.index(pred['suggested_condition']);q=c.CLASSES.index(pred['baseline_condition'])
            cc[a][b]+=1;baseline[a][q]+=1
            naccepted+=pred['accepted_condition'] is not None
            correct_accepted+=pred['accepted_condition']==y
        return {'rows':len(rows),'model_correct':sum(r[i] for i,r in enumerate(cc)),
                'baseline_correct':sum(r[i] for i,r in enumerate(baseline)),'accepted':naccepted,'accepted_correct':correct_accepted,
                'model_confusion':cc,'baseline_confusion':baseline}
    options=[.15,.45,.72,.9]
    grid=[dict(shrinkage=t,metrics=evalset(build(t),s['dev'])) for t in options]
    best=max(range(len(options)),key=lambda i:(grid[i]['metrics']['model_correct'],-i))
    m=build(options[best]);held=evalset(m,s['test'])
    metrics={'source_archive_sha256':ZIP,'source_members_sha256':FILES,'source_cycles':2205,'transient_cycles_excluded':ntrans,'identical_trace_rows_excluded':duplicates,
             'split_scope':'whole-other-component configuration (valve/pump/accumulator), stable cycles only, disjoint group IDs',
             'splits':{k:{'rows':len(v),'groups':len({row[2] for row in v}),'labels':dict(collections.Counter(y for _,y,_,_,__ in v)),
                          'sha256':sha(dump([[idx,y,g,sha(dump(z))] for idx,y,g,vec,z in v]))} for k,v in s.items()},
             'validation':grid,'selected':best,'heldout':held}
    examples=[next(row for row in s['test'] if row[1]==state and c.classify(m,row[3])['accepted_condition']==state) for state in c.CLASSES]
    def rec(indices):
        b=io.StringIO();w=csv.writer(b,lineterminator='\n');w.writerow(c.FIELDS)
        for idx,_,__,___,z in examples:
            for i in indices:w.writerow((f'bench-{idx}',i,*[x[i] for x in z]))
        return b.getvalue()
    example=rec(range(60)); missing=rec(range(59))
    return {'weights.json':m,'evaluation.json':metrics,'example.csv':example,'short-example.csv':missing,
            'example-audit.json':c.quality(c.parse(example)),'example-result.json':c.review(m,c.parse(example))}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for k,v in fit(fetch()).items():(a.output/k).write_bytes(v.encode() if isinstance(v,str) else dump(v))
if __name__=='__main__':main()
