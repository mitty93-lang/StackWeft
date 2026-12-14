"""Stage measured label records and export only an explicitly reviewed batch."""
import argparse
import csv
import hashlib
import io
import json
import math
import statistics
import sys
from pathlib import Path

CREATOR = 'Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
SOURCE = 'https://archive.ics.uci.edu/dataset/288/leaf'
FEATURES = ['eccentricity','aspect_ratio','elongation','solidity','stochastic_convexity',
            'isoperimetric_factor','max_indentation','lobedness','average_intensity',
            'average_contrast','smoothness','third_moment','uniformity','entropy']


def serial(x):
    return (json.dumps(x, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def load(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            if key in out:
                raise ValueError(f'duplicate JSON key: {key}')
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def store(path, obj):
    content = serial(obj)
    with Path(path).open('xb') as fh:
        fh.write(content)


def measure(x):
    if not isinstance(x, (tuple,list)) or len(x) != len(FEATURES):
        raise ValueError('expected 14 features')
    if any(type(v) not in (int,float) or not math.isfinite(v) or not 0 <= v <= 1000000 for v in x):
        raise ValueError('expected finite nonnegative features within the declared range')
    return tuple(map(float,x))


def load_training(raw):
    rows, vectors = {}, set()
    for a in csv.reader(io.StringIO(raw.decode('utf-8')), strict=True):
        label, item, *f = a
        key = (int(label),int(item))
        x = measure(tuple(map(float,f)))
        if min(key) < 1 or key in rows or x in vectors:
            raise ValueError('duplicate specimen, duplicate features or invalid identifier')
        rows[key] = x
        vectors.add(x)
    return rows


def split(rows):
    a,b,c = {},{},{}
    for label in sorted({k[0] for k in rows}):
        subset = sorted([k for k in rows if k[0]==label],key=lambda k:sha(serial(rows[k])))
        if len(subset) < 6:
            raise ValueError('need six examples per class')
        for k in subset[:-4]: a[k] = rows[k]
        for k in subset[-4:-2]: b[k] = rows[k]
        for k in subset[-2:]: c[k] = rows[k]
    return a,b,c


def fit(train):
    groups = {str(k): [x for pair,x in train.items() if pair[0]==k]
              for k in sorted({pair[0] for pair in train})}
    scale = [max(1e-12,statistics.pstdev(col)) for col in zip(*train.values())]
    return {'features':FEATURES,'scale':scale,
            'centroids':{k:[statistics.fmean(col) for col in zip(*rows)] for k,rows in groups.items()},
            'attribution':CREATOR}


def rank(x,model,columns=14):
    x=measure(x)
    scale=model['scale']
    result=sorted((math.fsum(((a-b)/s)**2 for a,b,s in list(zip(x,mean,scale))[:columns]),int(key))
                  for key,mean in model['centroids'].items())
    return result[0][1], result[0][0], result[1][0]-result[0][0]


def train(raw):
    tr,cal,te=split(load_training(raw))
    m=fit(tr)
    # Choose a known-class coverage threshold on calibration rows only. It
    # organizes a queue and is not a probability of correct classification.
    distances=sorted(rank(x,m)[1] for x in cal.values())
    m['distance_limit']=distances[math.ceil(.90*len(distances))-1]
    m['source_sha256']=sha(raw)
    pred=[(k,rank(x,m),rank(x,m,6)[0]) for k,x in te.items()]
    metrics={'train_records':len(tr),'calibration_records':len(cal),'heldout_records':len(te),
             'heldout_sha256':sha(serial([[list(k),x] for k,x in te.items()])),
             'source_sha256':sha(raw),
             'holdout':{'correct':sum(r[0]==k[0] for k,r,b in pred),
                        'shape_only':sum(b==k[0] for k,r,b in pred),
                        'distance_held':sum(r[1]>m['distance_limit'] for k,r,b in pred)}}
    return m,metrics,te


def stage(doc, model):
    if (doc.get('source') != SOURCE or doc.get('license') != 'CC-BY-4.0' or
        doc.get('source_sha256') != model['source_sha256'] or not doc.get('batch')):
        raise ValueError('source, license, batch or frozen archive does not match the supported intake contract')
    rows=doc['records']
    if not isinstance(rows,list) or not 1 <= len(rows) <= 10000:
        raise ValueError('expected 1..10000 records')
    seen=set(); items=[]
    for row in rows:
        item=row['id']
        if not isinstance(item,str) or not item or len(item)>80 or item in seen:
            raise ValueError('invalid or duplicate specimen record ID')
        seen.add(item)
        label=row['declared_class']
        if type(label) is not int or str(label) not in model['centroids']:
            raise ValueError('unknown declared class')
        f=measure(row['features'])
        inferred,distance,margin=rank(f,model)
        reasons=[]
        if inferred != label: reasons.append('class-disagreement')
        if distance > model['distance_limit']: reasons.append('outside-calibrated-distance')
        items.append({'id':item,'declared_class':label,'features':list(f),
                      'suggested_class':inferred,'distance':round(distance,9),
                      'margin':round(margin,9),'review_reasons':reasons})
    return {'schema':'stackweft.leafintake.stage.v1','source':SOURCE,
            'source_sha256':model['source_sha256'],'license':'CC-BY-4.0',
            'batch':doc['batch'],'model_sha256':sha(serial(model)),
            'records':sorted(items,key=lambda x:x['id'])}


def publish(staged_raw, review):
    st=load(staged_raw)
    if (st.get('schema')!='stackweft.leafintake.stage.v1' or st.get('source')!=SOURCE or
        st.get('license')!='CC-BY-4.0' or review.get('stage_sha256')!=sha(staged_raw)
        or not isinstance(review.get('reviewer'),str) or not review['reviewer'].strip()):
        raise ValueError('publication declaration is not bound to the exact staged candidate')
    decisions=review['decisions']; records=st['records']
    if serial(st) != staged_raw or not isinstance(records, list) or not 1 <= len(records) <= 10000:
        raise ValueError('staged bytes must match canonical batch format')
    ids = [r['id'] for r in records]
    if any(not isinstance(i, str) or not i or len(i)>80 for i in ids) or ids != sorted(set(ids)):
        raise ValueError('staged record IDs must be unique and sorted')
    for record in records:
        measure(record['features'])
        if (type(record['declared_class']) is not int or record['declared_class'] < 1
                or not isinstance(record['review_reasons'],list)
                or any(v not in {'class-disagreement','outside-calibrated-distance'} for v in record['review_reasons'])):
            raise ValueError('staged record is invalid')
    if not isinstance(decisions,dict) or set(decisions)!={r['id'] for r in records}:
        raise ValueError('each record requires exactly one explicit disposition')
    released=[]; excluded=[]
    for r in records:
        d=decisions[r['id']]
        decision, note = d['decision'],d.get('note','')
        if decision not in {'accept','exclude'} or not isinstance(note,str):
            raise ValueError('decisions are accept or exclude with an optional note')
        if (r['review_reasons'] or decision=='exclude') and not note.strip():
            raise ValueError('flagged or excluded records require a written disposition')
        if decision=='accept':
            released.append({k:r[k] for k in ('id','declared_class','features')})
        else:
            excluded.append(r['id'])
    if not released:
        raise ValueError('no records were accepted')
    return {'schema':'stackweft.leafintake.publication.v1','attribution':CREATOR,
            'source':st['source'],'source_sha256':st['source_sha256'],'license':st['license'],
            'batch':st['batch'],'source_stage_sha256':sha(staged_raw),
            'reviewer_declaration_sha256':sha(serial(review)),
            'feature_order':FEATURES,'records':released,'excluded_ids':excluded}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest='action',required=True)
    for name,names in [('train',['data','output']),('stage',['batch','weights','output']),
                       ('publish',['stage','review','output'])]:
        sub=subs.add_parser(name)
        for key in names:sub.add_argument(key,type=Path)
    a=p.parse_args()
    try:
        if a.action=='train':
            weights,metrics,_=train(a.data.read_bytes())
            a.output.mkdir()
            store(a.output/'weights.json',weights)
            store(a.output/'evaluation.json',metrics)
        elif a.action=='stage':
            candidate=stage(load(a.batch.read_bytes()),load(a.weights.read_bytes()))
            store(a.output,candidate)
        else:
            candidate=publish(a.stage.read_bytes(),load(a.review.read_bytes()))
            store(a.output,candidate)
    except (ValueError,TypeError,KeyError,OSError,OverflowError,csv.Error,AttributeError) as e:
        print(f'LeafIntake: {e}',file=sys.stderr)
        return 2
    return 0


if __name__=='__main__': raise SystemExit(main())
