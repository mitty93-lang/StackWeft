"""Fit an opening continuation model from one immutable CC0 Lichess archive."""
import argparse, collections, datetime as dt, hashlib, io, json, pathlib, re, urllib.request
import openingstencil as s
URL='https://database.lichess.org/standard/lichess_db_standard_rated_2013-01.pgn.zst'
HASH='aa40b3671fa3cf1072eb182892cd90b0e1e003a4a5943492f64b77e7f3fd1635'
MAX=24*1024*1024
START=dt.date(2013,1,1)
TRAIN_END=dt.date(2013,1,21)
DEV_END=dt.date(2013,1,26)
END=dt.date(2013,1,31)
RESULTS={'1-0','0-1','1/2-1/2','*'}
sha=lambda b:hashlib.sha256(b).hexdigest()
def canonical(x):return (json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode()
def fetch():
    with urllib.request.urlopen(URL,timeout=90) as f:return f.read(MAX+1)
def parse_pgn(data):
    if len(data)>MAX or sha(data)!=HASH:raise ValueError('source archive SHA mismatch')
    import zstandard
    f=io.TextIOWrapper(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(data)),encoding='utf-8')
    current=None;play=[];fresh=False
    def emit():
        if not current or not play:return None
        seq=[]
        txt=' '.join(play)
        txt=re.sub(r'\{[^}]*\}',' ',txt)
        # Published snapshot is main-line games. Decline ambiguous variation syntax.
        if '(' in txt or ')' in txt:return None
        txt=re.sub(r'\d+\.{1,3}|\$\d+',' ',txt)
        for x in txt.split():
            if x in RESULTS:break
            x=x.rstrip('!?')
            if not s.SAN.fullmatch(x):return None
            seq.append(x)
        if len(seq)<s.DEPTH:return None
        return current,sha(canonical(seq)),tuple(seq[:s.DEPTH])
    for line in f:
        line=line.strip()
        if line.startswith('[Event '):
            if fresh:
                r=emit()
                if r:yield r
            fresh=True;current=None;play=[]
        elif (m:=re.fullmatch(r'\[UTCDate "(\d{4})\.(\d{2})\.(\d{2})"\]',line)):
            current=dt.date(*map(int,m.groups()))
        elif line and not line.startswith('['):play.append(line.split(';',1)[0])
    r=emit()
    if r:yield r
def split(b):
    rows={'train':[],'dev':[],'test':[]};under=0;valid=0
    for day,hash_,moves in parse_pgn(b):
        valid+=1
        if not START<=day<=END:
            under+=1;continue
        fold='train' if day<=TRAIN_END else 'dev' if day<=DEV_END else 'test'
        rows[fold].append((day.isoformat(),hash_,moves))
    before={f:len(rs) for f,rs in rows.items()};seen=set()
    for f in ('test','dev','train'):
        keep=[]
        for row in sorted(rows[f]):
            if row[1] in seen:continue
            seen.add(row[1]);keep.append(row)
        rows[f]=keep
    return rows,{'parsed_complete_san_games':valid,'excluded_outside_january_utc':under,
                 'exact_whole_move_dupes_removed':{f:before[f]-len(rows[f]) for f in rows}}
def fit(data):
    samples,receipt=split(data)
    full=collections.defaultdict(collections.Counter); suffix=collections.defaultdict(collections.Counter); marginal=collections.defaultdict(collections.Counter)
    for _,__,moves in samples['train']:
        for d,nextm in enumerate(moves):
            full[s.key(moves[:d])][nextm]+=1
            if d:suffix[f'{d}|'+moves[d-1]][nextm]+=1
            marginal[str(d)][nextm]+=1
    shortlist=lambda b,lim:dict(sorted(b.items(),key=lambda q:(-q[1],q[0]))[:lim])
    nodes=sorted(full,key=lambda k:(-sum(full[k].values()),k))[:620]
    m={'schema':'openingstencil.book.v1','attribution':s.ATTR,'max_ply':s.DEPTH,
       'full':{k:shortlist(full[k],12) for k in nodes if sum(full[k].values())>=12},
       'suffix':{k:shortlist(v,28) for k,v in suffix.items() if sum(v.values())>=12},
       'marginal':{k:shortlist(v,40) for k,v in marginal.items()}}
    def evaluate(model,roll):
        groups={p:collections.Counter() for p in (4,5,6)}
        for _,__,moves in roll:
            for ply in (4,5,6):
                row=groups[ply];row['targets']+=1
                given=moves[:ply-1];want=moves[ply-1]
                a=s.rankings(model,given);b=s.rankings(model,given,True)
                if not a:continue
                row['covered']+=1
                row['model_top1']+=a[0][0]==want
                row['baseline_top1']+=b[0][0]==want
                row['model_top3']+=want in [x[0] for x in a[:3]]
                row['baseline_top3']+=want in [x[0] for x in b[:3]]
        total=collections.Counter()
        for r in groups.values():total.update(r)
        return {'ply':{str(k):dict(v) for k,v in groups.items()},'total':dict(total)}
    grid=[];opts=[[1,0,0],[1,8,4],[1,18,8],[1,32,16]]
    for params in opts:
        model=dict(m,smoothing=params)
        grid.append({'weights':params,'validation':evaluate(model,samples['dev'])})
    best=max(range(len(grid)),key=lambda i:(grid[i]['validation']['total']['model_top1'],-i))
    m=s.validate(dict(m,smoothing=opts[best]))
    results={'source_sha256':HASH,'utc_windows':{'train':['2013-01-01','2013-01-21'],'dev':['2013-01-22','2013-01-26'],'test':['2013-01-27','2013-01-31']},
             'archive_filtering':receipt,'splits':{k:{'games':len(v),'sha256':sha(canonical([[date,h] for date,h,_ in v]))} for k,v in samples.items()},
             'positions':len(m['full']),'evaluation_plies':[4,5,6],'development_grid':grid,'selected_index':best,'heldout':evaluate(m,samples['test'])}
    # Use genuine held-out move fragments, without account names, game IDs, or game results.
    exercises=[]
    for _,__,seq in samples['test']:
        prefix=list(seq[:4]);obs=seq[4]
        if any(g['moves']==prefix for g in exercises):continue
        r=s.rankings(m,prefix)
        if not r or obs not in [x[0] for x in r[:5]]:continue
        exercises.append({'id':f'practice-{len(exercises)+1}','moves':prefix,'observed':obs})
        if len(exercises)==4:break
    if len(exercises)!=4:raise ValueError('no practice cases')
    p={'items':exercises};test=exercises[0];req={'moves':test['moves'],'limit':5}
    return {'weights.json':m,'evaluation.json':results,'practice.json':p,'quiz-result.json':s.quiz(p),
            'example.json':req,'example-result.json':s.rank(m,req),'check-result.json':s.check(p,test['id'],test['observed'])}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('output',type=pathlib.Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=True)
    for k,v in fit(fetch()).items():(a.output/k).write_bytes(canonical(v))
if __name__=='__main__':main()
