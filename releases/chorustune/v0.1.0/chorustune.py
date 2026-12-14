"""Adapt a portable acoustic-feature classifier using whole labeled recordings."""
import argparse,collections,csv,hashlib,io,json,math,statistics,sys,zipfile
from pathlib import Path
PIN='f440702d581b8d7edf2cd7ed336abe3211fc686792eef3b2665a6f3008bbbc81'
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
LABELS=('Bufonidae','Dendrobatidae','Hylidae','Leptodactylidae')
C=22;F=tuple(f'MFCCs_{j:2d}' for j in range(1,C+1))
WEIGHTS=(0,.15,.35,.6,1)
def dump(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
    def hook(pairs):
        d={}
        for a,b in pairs:
            if a in d:raise ValueError('duplicate JSON field')
            d[a]=b
        return d
    return json.loads(Path(p).read_bytes(),object_pairs_hook=hook)
def number(v,limit):
    if type(v) not in (float,int) or not -limit<=v<=limit:raise ValueError('invalid feature value')
    return v
def recording(samples):
    if type(samples) is not list or not 2<=len(samples)<=10000:raise ValueError('expected at least two complete measured syllables')
    if any(type(x) is not list or len(x)!=C for x in samples):raise ValueError('expected 22 MFCC features per syllable')
    cols=[tuple(number(v,1.000001) for v in c) for c in zip(*samples)]
    return [round(statistics.fmean(c),10) for c in cols]+[round(statistics.pstdev(c),10) for c in cols]
def group_mean(xs):return [round(statistics.fmean(c),12) for c in zip(*xs)]
def valid_vec(x):
    if type(x) is not list or len(x)!=2*C:raise ValueError('invalid recording summary')
    return [number(v,1.000001) for v in x]
def fit(rows):
    use={k:[r['summary'] for r in rows if r['label']==k] for k in LABELS}
    if any(not v for v in use.values()):raise ValueError('missing base family')
    centers={k:group_mean(v) for k,v in use.items()}
    # Estimate residual scaling within classes; a floor avoids overweighting constant MFCCs.
    residuals=[[(a-b)**2 for a,b in zip(r['summary'],centers[r['label']])] for r in rows]
    scales=[round(max(.026,math.sqrt(statistics.fmean(col))),12) for col in zip(*residuals)]
    return {'schema':'chorustune-calibrated-centroid-v1','creator':CREDIT,'base':centers,
            'base_count':{k:len(v) for k,v in use.items()},'scale':scales,'adaptation':{},'blend':0,'base_ids':sorted(sha(r['recording_id'].encode()) for r in rows),'calibration_ids':[]}
def validate(w):
    keys={'schema','creator','base','base_count','scale','adaptation','blend','base_ids','calibration_ids'}
    if type(w) is not dict or set(w)!=keys or w['schema']!='chorustune-calibrated-centroid-v1' or w['creator']!=CREDIT or type(w['blend']) not in (float,int) or w['blend'] not in WEIGHTS:
        raise ValueError('invalid calibrated weights')
    if type(w['base']) is not dict or set(w['base'])!=set(LABELS) or set(w['base_count'])!=set(LABELS) or any(type(n) is not int or not 1<=n<=10000 for n in w['base_count'].values()):raise ValueError('invalid family schema')
    for x in w['base'].values():valid_vec(x)
    if any(v<=0 for v in valid_vec(w['scale'])) or type(w['adaptation']) is not dict or set(w['adaptation'])-set(LABELS):raise ValueError('invalid scale or adaptation')
    for field in ('base_ids','calibration_ids'):
        y=w[field]
        if type(y) is not list or any(type(k) is not str or len(k)!=64 or any(c not in '0123456789abcdef' for c in k) for k in y) or len(set(y))!=len(y):raise ValueError('invalid recording digests')
    if set(w['base_ids'])&set(w['calibration_ids']):raise ValueError('overlapping base and adaptation recordings')
    for x in w['adaptation'].values():valid_vec(x)
    return w
def adapt(w,rows,blend):
    validate(w)
    if type(rows) is not list or not 1<=len(rows)<=2000 or type(blend) not in (float,int) or blend not in WEIGHTS:raise ValueError('invalid calibration or blend strength')
    groups=collections.defaultdict(list);ids=set()
    for r in rows:
        if type(r) is not dict or set(r)!={'recording_id','label','summary'} or type(r['recording_id']) is not str or not 1<=len(r['recording_id'])<=120 or r['recording_id'] in ids or r['label'] not in LABELS:
            raise ValueError('invalid or repeated labeled complete recording')
        groups[r['label']].append(valid_vec(r['summary']));ids.add(r['recording_id'])
    hashes=sorted(sha(k.encode()) for k in ids)
    if set(hashes)&set(w['base_ids']):raise ValueError('adaptation overlaps base recordings')
    return {**w,'adaptation':{k:group_mean(v) for k,v in groups.items()},'blend':int(blend) if blend in (0,1) else blend,'calibration_ids':hashes}
def infer(w,x):
    x=valid_vec(x);dist={}
    for y,a in w['base'].items():
        b=w['adaptation'].get(y,a);u=w['blend']
        dist[y]=math.fsum(((n-((1-u)*m+u*k))/s)**2 for n,m,k,s in zip(x,a,b,w['scale']))
    best=sorted(dist,key=lambda v:(dist[v],v))
    return {'family':best[0],'alternate':best[1],'distance_gap':round(dist[best[1]]-dist[best[0]],9)}
def archive(path):
    raw=Path(path).read_bytes()
    if sha(raw)!=PIN:raise ValueError('source checksum mismatch')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=list(csv.DictReader(io.StringIO(z.read('Frogs_MFCCs.csv').decode('utf8'))))
    if len(rows)!=7195:raise ValueError('unexpected syllable count')
    groups={};kinds={}
    for r in rows:
        k=r['RecordID'];y=r['Family']
        if k in kinds and kinds[k]!=y or y not in LABELS:raise ValueError('recording label conflict')
        groups.setdefault(k,[]).append([float(r[f]) for f in F]);kinds[k]=y
    if len(groups)!=60:raise ValueError('unexpected recording count')
    return [{'recording_id':k,'label':kinds[k],'summary':recording(v)} for k,v in groups.items() if len(v)>=2]
def metric(w,rows):
    outcomes=[(r['label'],infer(w,r['summary'])['family']) for r in rows]
    support={k:sum(y==k for y,_ in outcomes) for k in LABELS}
    per={k:sum(y==p==k for y,p in outcomes) for k in LABELS}
    return dict(rows=len(rows),correct=sum(per.values()),macro_recall=round(statistics.fmean(per[k]/support[k] for k in LABELS),8),support=support,per_label_correct=per)
def qualify(base,candidate,rows):
    validate(base);validate(candidate)
    if any(base[k]!=candidate[k] for k in ('base','base_ids','base_count','scale')) or base['adaptation']:
        raise ValueError('candidate and baseline are not the same base model')
    if type(rows) is not list or not 4<=len(rows)<=2000:
        raise ValueError('expected between four and 2000 whole recordings')
    seen=set()
    for r in rows:
        if type(r) is not dict or set(r)!={'recording_id','label','summary'} or type(r['recording_id']) is not str or not r['recording_id'] or r['recording_id'] in seen or r['label'] not in LABELS:
            raise ValueError('invalid or repeated qualification recording')
        seen.add(r['recording_id']);valid_vec(r['summary'])
    if {r['label'] for r in rows}!=set(LABELS):
        raise ValueError('qualification cohort must cover every family')
    held={sha(k.encode()) for k in seen}
    if held&(set(candidate['base_ids'])|set(candidate['calibration_ids'])):
        raise ValueError('qualification overlaps fitted or calibration recording')
    b=metric(base,rows);a=metric(candidate,rows)
    passes=a['macro_recall']>b['macro_recall'] and a['correct']>=b['correct']
    return {'before':b,'after':a,'eligible_for_reviewer_promotion':passes,
            'rule':'strict macro recall improvement, no loss of correct whole recordings',
            'recommended':'candidate' if passes else 'retain_base','cohort_sha256':sha(dump(rows))}
def train(path):
    data=archive(path);s={k:[] for k in ('base','calibration','development','test')}
    for y in LABELS:
        xs=sorted((r for r in data if r['label']==y),key=lambda r:sha(('chorustune1-'+r['recording_id']).encode()))
        n=len(xs); a=max(1,min(n-3,n//2));b=a+max(1,n//6);c=b+max(1,n//7)
        for name,items in zip(s,(xs[:a],xs[a:b],xs[b:c],xs[c:])):s[name].extend(items)
    if any(len({r['label'] for r in rows})!=4 for rows in s.values()):raise ValueError('partition misses family')
    base=fit(s['base'])
    dev={str(f):metric(adapt(base,s['calibration'],f),s['development']) for f in WEIGHTS}
    chosen=max(WEIGHTS,key=lambda f:(dev[str(f)]['macro_recall'],dev[str(f)]['correct'],-f))
    tuned=adapt(base,s['calibration'],chosen)
    majority=max(LABELS,key=lambda k:base['base_count'][k])
    test=s['test']; example=test[0]['summary']
    before=metric(base,test);after=metric(tuned,test)
    e={'dataset_sha256':PIN,'split_ids':{k:sorted(r['recording_id'] for r in rs) for k,rs in s.items()},'source_recordings':60,'eligible_recordings':len(data),
       'test_partition_sha256':sha(dump(test)),'development':dev,'chosen_blend':chosen,
       'test':{'base':before,'adapted':after,'majority_correct':sum(r['label']==majority for r in test)}}
    return {'weights':tuned,'base-weights':base,'calibration':s['calibration'],'evaluation':e,'example':example,'example-result':infer(tuned,example),'qualification-example':test,'qualification-result':qualify(base,tuned,test)}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('train');q.add_argument('source');q.add_argument('output',type=Path)
    q=s.add_parser('adapt');q.add_argument('weights');q.add_argument('calibration');q.add_argument('output',type=Path);q.add_argument('--blend',type=float,required=True,choices=WEIGHTS)
    q=s.add_parser('qualify');q.add_argument('baseline');q.add_argument('candidate');q.add_argument('cohort')
    q=s.add_parser('predict');q.add_argument('weights');q.add_argument('summary')
    q=s.add_parser('summarize');q.add_argument('syllables')
    a=p.parse_args()
    try:
        if a.cmd=='train':
            result=train(a.source);a.output.mkdir()
            for k,v in result.items():(a.output/(k+'.json')).write_bytes(dump(v))
        elif a.cmd=='adapt':
            adapted=adapt(read(a.weights),read(a.calibration),a.blend)
            with a.output.open('xb') as f:f.write(dump(adapted))
        elif a.cmd=='qualify':sys.stdout.write(dump(qualify(read(a.baseline),read(a.candidate),read(a.cohort))).decode())
        elif a.cmd=='predict':sys.stdout.write(dump(infer(validate(read(a.weights)),read(a.summary))).decode())
        else:sys.stdout.write(dump(recording(read(a.syllables))).decode())
    except (OSError,TypeError,ValueError,KeyError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
