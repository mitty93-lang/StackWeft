"""Offline historical annealing record comparison and review prioritization."""
import argparse,csv,hashlib,json,math,sys
from collections import Counter
from pathlib import Path
DIR=Path(__file__).resolve().parent
# Exclude the class and three direct measured mechanical properties.
COLS=[i for i in range(38) if i not in (3,4,8)]
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def rows(path,labeled):
    if path.stat().st_size>2<<20:raise ValueError('input exceeds 2 MiB')
    with path.open(encoding='ascii',newline='') as f:
        result=list(csv.reader(f))
    if not result or len(result)>10000:raise ValueError('expected 1 to 10000 records')
    for row in result:
        if len(row)!=(39 if labeled else 38) or any(not x or len(x)>24 or not all(c.isalnum() or c in '?.-' for c in x) for x in row):
            raise ValueError('invalid historical record')
        if labeled and row[-1] not in {'1','2','3','4','5','U'}:raise ValueError('invalid recorded class')
    return result
def predict(w,row):
    values=[row[i] for i in w['columns']]
    unseen=sum(v!='?' and v not in w['vocab'][j] for j,v in enumerate(values))
    ranked=[]
    for c,n in w['classes'].items():
        score=math.log(n/sum(w['classes'].values()))
        for j,v in enumerate(values):
            if v=='?':continue
            k=len(w['vocab'][j])+1
            score+=math.log((1+w['counts'][c][j].get(v,0))/(w['known'][c][j]+k))
        ranked.append((score,c))
    ranked.sort(key=lambda r:(-r[0],r[1]))
    return ranked[0][1],unseen,round(ranked[0][0]-ranked[1][0],7)
def training():
    train=rows(DIR/'anneal.data',True);test=rows(DIR/'anneal.test',True)
    classes=Counter(r[-1] for r in train)
    vocab=[sorted({r[j] for r in train}-{ '?' }) for j in COLS]
    counts={c:[dict(Counter(r[j] for r in train if r[-1]==c and r[j]!='?')) for j in COLS] for c in sorted(classes)}
    w=dict(columns=COLS,classes=dict(sorted(classes.items())),vocab=vocab,counts=counts,known={c:[sum(d.values()) for d in v] for c,v in counts.items()})
    seen={tuple(r[:-1]) for r in train}
    scores={};excluded=0; baseline=sorted(classes,key=lambda c:(-classes[c],c))[0]
    for idx,r in enumerate(test,1):
        if tuple(r[:-1]) in seen:excluded+=1;continue
        seen.add(tuple(r[:-1]));truth=r[-1];predicted,_,_=predict(w,r)
        v=scores.setdefault(truth,[0,0,0]);v[0]+=1;v[1]+=predicted==truth;v[2]+=baseline==truth
    e=dict(train=len(train),official_test=len(test),excluded_repeated=excluded,heldout=sum(v[0] for v in scores.values()),
           model_correct=sum(v[1] for v in scores.values()),baseline_correct=sum(v[2] for v in scores.values()),
           model_macro=round(sum(v[1]/v[0] for v in scores.values())/len(scores),8),
           baseline_macro=round(sum(v[2]/v[0] for v in scores.values())/len(scores),8),per_class=scores,
           dataset_sha256={n:digest(DIR/n) for n in ('anneal.data','anneal.test')})
    return w,e
def dump(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    a=sub.add_parser('train');a.add_argument('out',type=Path)
    a=sub.add_parser('review');a.add_argument('csv',type=Path)
    a=p.parse_args()
    try:
        if a.cmd=='train':
            w,e=training();a.out.mkdir();(a.out/'weights.json').write_text(dump(w));(a.out/'evaluation.json').write_text(dump(e));print(dump(e),end='')
        else:
            w=json.loads((DIR/'verified-run/weights.json').read_text())
            findings=[]
            for i,r in enumerate(rows(a.csv,False),1):
                if sum(r[j]!='?' for j in w['columns'])<3:
                    findings.append(dict(line=i,state='insufficient_metadata'))
                    continue
                c,n,g=predict(w,r)
                findings.append(dict(line=i,state='review_unseen' if n else 'suggestion',archive_class=c,unseen_fields=n,log_score_margin=g))
            print(dump(dict(records=findings)),end='')
        return 0
    except (OSError,ValueError,csv.Error) as e:
        print(f'AnnealDesk: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
