"""Train a historical benchmark and assess model forecasts offline."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
FEATURES=['zurich_class','largest_spot','spot_distribution','activity','evolution',
          'prior_24h','historically_complex','newly_complex','region_area','spot_area']
DOMAINS=['ABCDEFH','XRSAHK','XOIC','12','123','123','12','12','12','12']

def encode(x):
    return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()

def sha(b): return hashlib.sha256(b).hexdigest()

def features(fields):
    if (not isinstance(fields,(list,tuple)) or len(fields)!=10
        or any(not isinstance(x,str) or len(x)!=1 or x not in allowed for x,allowed in zip(fields,DOMAINS))):
        raise ValueError('invalid historical active-region feature code')
    return tuple(fields)

def read_records(raw):
    lines=raw.decode('ascii').splitlines()
    if not lines or '1978 FLARE DATA' not in lines[0]: raise ValueError('not the supported corrected 1978 archive')
    rows=[]
    for i,l in enumerate(lines[1:],2):
        if not l.strip(): continue
        fields=l.split()
        if len(fields)!=13 or any(not s.isascii() or not s.isdecimal() or len(s)>2 for s in fields[10:]):
            raise ValueError(f'invalid record at line {i}')
        # Stable case key does not expose file order as a sorting tiebreaker.
        k=sha(f'flared2-line-{i}'.encode())[:16]
        rows.append((k,features(fields[:10]),int(fields[10])>0))
    if len(rows)!=1066: raise ValueError('expected the full 1066-record corrected archive')
    return rows

def split(records):
    train=[]; dev=[]; hold=[]
    for item in records:
        g=int(sha(encode(item[1]))[:12],16)%10
        (hold if g<2 else dev if g<4 else train).append(item)
    return tuple(sorted(group) for group in (train,dev,hold))

def fit(rows):
    domains=[{v:[0,0] for v in d} for d in DOMAINS]
    outcomes=[0,0]
    for _,x,y in rows:
        outcomes[y]+=1
        for hist,v in zip(domains,x): hist[v][y]+=1
    return {'features':FEATURES,'outcomes':outcomes,'counts':domains}

def predict_one(model, x, columns, weight):
    x=features(x)
    outcomes=model['outcomes']
    logit=math.log((outcomes[1]+1)/(outcomes[0]+1))
    for j in columns:
        bucket=model['counts'][j]
        neg,pos=bucket[x[j]]
        logit += weight*math.log((pos+1)/(outcomes[1]+len(bucket))*(outcomes[0]+len(bucket))/(neg+1))
    return round(1/(1+math.exp(-logit)),8)

def challenge(hold,dataset_sha):
    return {'schema':'stackweft.spotledger.challenge.v1','source_sha256':dataset_sha,
            'cases':[{'id':k,'features':list(x)} for k,x,_ in hold]}

def checked_cases(ch):
    if ch.get('schema')!='stackweft.spotledger.challenge.v1':
        raise ValueError('invalid challenge schema')
    cases=ch['cases']
    if not isinstance(cases,list) or not 1<=len(cases)<=2000: raise ValueError('expected 1..2000 cases')
    ids=set()
    for c in cases:
        k=c['id']
        if not isinstance(k,str) or not k or len(k)>64 or k in ids: raise ValueError('invalid or duplicate case identifier')
        ids.add(k)
        features(c['features'])
    return cases

def forecast(model,ch):
    if model.get('schema')!='stackweft.spotledger.model.v1' or model['source_sha256']!=ch['source_sha256']:
        raise ValueError('model and challenge have different provenance')
    cases=checked_cases(ch)
    return {'schema':'stackweft.spotledger.forecast.v1','challenge_sha256':sha(encode(ch)),
            'predictions':[{'id':r['id'],'p':predict_one(model,r['features'],range(10),model['weight'])} for r in cases]}

def evaluate(ch,forecast_doc,truth,budget):
    if forecast_doc.get('schema')!='stackweft.spotledger.forecast.v1' or forecast_doc['challenge_sha256']!=sha(encode(ch)):
        raise ValueError('forecast does not bind to the exact challenge')
    cases=checked_cases(ch)
    ids={r['id'] for r in cases}
    if not isinstance(truth,dict) or set(truth)!=ids or any(type(y) is not bool for y in truth.values()):
        raise ValueError('truth labels do not cover the challenge')
    if type(budget) is not int or not 1<=budget<=len(ids): raise ValueError('review budget must fit challenge')
    scored={}
    for p in forecast_doc['predictions']:
        k,v=p['id'],p['p']
        if k not in ids or k in scored or type(v) not in (float,int) or not 0<=v<=1:
            raise ValueError('unknown/duplicate case or invalid probability')
        scored[k]=v
    if set(scored)!=ids: raise ValueError('forecast is incomplete')
    queue=sorted(scored,key=lambda k:(-scored[k],k))[:budget]
    bins=[]
    for j in range(5):
        group=[k for k,v in sorted(scored.items()) if min(int(v*5),4)==j]
        bins.append({'bucket':j,'count':len(group),
                     'mean_probability':round(math.fsum(scored[k] for k in group)/len(group),8) if group else None,
                     'outcomes_positive':sum(truth[k] for k in group)})
    return {'cases':len(ids),'observed_positive':sum(truth.values()),
            'budget':budget,'selected_actual_positive':sum(truth[k] for k in queue),
            'brier':round(math.fsum((scored[k]-truth[k])**2 for k in sorted(ids))/len(ids),8),
            'calibration_buckets':bins,'review_ids':queue,'challenge_sha256':sha(encode(ch))}

def train(raw):
    train,dev,hold=split(read_records(raw))
    m=fit(train)
    candidates=[(.25,),(0.5,),(1.0,)]
    for j,(w,) in enumerate(candidates):
        brier=math.fsum((predict_one(m,x,range(10),w)-y)**2 for _,x,y in dev)/len(dev)
        candidates[j]=(brier,w)
    selected=min(candidates)[1]
    m.update(schema='stackweft.spotledger.model.v1',source_sha256=sha(raw),weight=selected,attribution=CREDIT)
    ch=challenge(hold,sha(raw))
    labels={k:y for k,_,y in hold}
    truth={'schema':'stackweft.spotledger.truth.v1','challenge_sha256':sha(encode(ch)),'labels':labels}
    pred=forecast(m,ch)
    budget=max(1,len(hold)//4)
    base=lambda f: dict(schema=pred['schema'],challenge_sha256=pred['challenge_sha256'],
                        predictions=[{'id':k,'p':f(x)} for k,x,_ in hold])
    naive=round((m['outcomes'][1]+1)/(sum(m['outcomes'])+2),8)
    contenders={'paired_model':pred,'constant':base(lambda x:naive),'prior_activity_only':base(lambda x:predict_one(m,x,(5,),1.0))}
    reports={n:evaluate(ch,d,labels,budget) for n,d in contenders.items()}
    summary={n:{k:r[k] for k in ('brier','selected_actual_positive')} for n,r in reports.items()}
    metrics={'source_sha256':sha(raw),'heldout_sha256':sha(encode(ch)),'train_records':len(train),
             'validation_records':len(dev),'heldout_records':len(hold),'observed_heldout_positive':sum(labels.values()),
             'review_budget':budget,'selected_weight':selected,'holdout':summary}
    return {'weights.json':m,'challenge.json':ch,'truth.json':truth,'example.json':pred,
            'example-result.json':reports['paired_model'],'evaluation.json':metrics}

def load(p):
    def pairs(items):
        result={}
        for k,v in items:
            if k in result: raise ValueError(f'duplicate JSON field: {k}')
            result[k]=v
        return result
    with p.open('rb') as f: raw=f.read(1_000_001)
    if len(raw)>1_000_000: raise ValueError('input exceeds one megabyte')
    return json.loads(raw,object_pairs_hook=pairs)

def save(p,v):
    with p.open('xb') as fh: fh.write(encode(v))

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='cmd',required=True)
    for n,args in [('train',['data','output']),('predict',['weights','challenge','output']),('grade',['challenge','forecast','truth','output'])]:
        a=sub.add_parser(n)
        for x in args:a.add_argument(x,type=Path)
        if n=='grade':a.add_argument('--budget',type=int,required=True)
    a=p.parse_args()
    try:
        if a.cmd=='train':
            with a.data.open('rb') as f: raw=f.read(200_001)
            if len(raw)>200_000: raise ValueError('source exceeds bounded archive')
            built=train(raw)
            a.output.mkdir()
            for k,v in built.items():save(a.output/k,v)
        elif a.cmd=='predict':
            save(a.output,forecast(load(a.weights),load(a.challenge)))
        else:
            ch,fore,truth=load(a.challenge),load(a.forecast),load(a.truth)
            if truth.get('schema')!='stackweft.spotledger.truth.v1' or truth['challenge_sha256']!=sha(encode(ch)):
                raise ValueError('answer key does not bind to the exact challenge')
            save(a.output,evaluate(ch,fore,truth['labels'],a.budget))
    except (ValueError, TypeError, KeyError, AttributeError, OverflowError, IndexError, OSError) as e:
        print(f'SpotLedger: {e}',file=sys.stderr); return 2
    return 0

if __name__=='__main__': raise SystemExit(cli())
