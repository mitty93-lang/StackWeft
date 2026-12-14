"""Create and compare immutable local experiment receipts."""
import argparse,hashlib,json,math,re,sys
from pathlib import Path
DIM=('dataset_sha256','cohort_sha256','metric','unit','direction','rows')
def stable(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def valid_measurement(x):
    if type(x) is not dict or set(x)!=set(DIM)|{'value','recipe'}:
        raise ValueError('invalid experiment fields')
    for k in DIM[:2]:
        if type(x[k]) is not str or not re.fullmatch('[0-9a-f]{64}',x[k]):raise ValueError('invalid dataset or cohort hash')
    for k in ('metric','unit','recipe'):
        if type(x[k]) is not str or not 1<=len(x[k])<=100 or not x[k].isprintable():raise ValueError('invalid metric, unit or recipe')
    if x['direction'] not in ('lower','higher') or type(x['rows']) is not int or not 1<=x['rows']<=10**9 or type(x['value']) not in (int,float) or not -1e20<=x['value']<=1e20 or not math.isfinite(x['value']):
        raise ValueError('invalid score or direction')
    return x
def make(weights,measurement):
    m=valid_measurement(measurement)
    q={'format':'trialstamp-receipt-v1','measurement':m,'weights_sha256':sha(weights)}
    return {**q,'receipt_sha256':sha(stable(q))}
def verify(q):
    if type(q) is not dict or set(q)!={'format','measurement','weights_sha256','receipt_sha256'} or q['format']!='trialstamp-receipt-v1' or type(q['weights_sha256']) is not str or not re.fullmatch('[0-9a-f]{64}',q['weights_sha256']):
        raise ValueError('invalid receipt schema')
    expected=sha(stable({k:v for k,v in q.items() if k!='receipt_sha256'}))
    if q['receipt_sha256']!=expected:raise ValueError('receipt hash mismatch')
    return valid_measurement(q['measurement'])
def compare(a,b):
    x,y=verify(a),verify(b)
    if any(x[k]!=y[k] for k in DIM):raise ValueError('cohort or metric contract differs')
    dx=y['value']-x['value']
    win='tie' if dx==0 else ('right' if (dx<0)==(x['direction']=='lower') else 'left')
    return {'left':x['recipe'],'right':y['recipe'],'winner':win,'right_minus_left':round(dx,10),**{k:x[k] for k in DIM}}
def read(path):
    def unique(pairs):
        q={}
        for k,v in pairs:
            if k in q:raise ValueError('repeated JSON field')
            q[k]=v
        return q
    return json.loads(Path(path).read_bytes(),object_pairs_hook=unique)
def main():
    a=argparse.ArgumentParser(description=__doc__);s=a.add_subparsers(dest='cmd',required=True)
    r=s.add_parser('record');r.add_argument('weights',type=Path);r.add_argument('measurement');r.add_argument('output',type=Path)
    r=s.add_parser('verify');r.add_argument('receipt');r.add_argument('weights',type=Path)
    r=s.add_parser('compare');r.add_argument('left');r.add_argument('right')
    q=a.parse_args()
    try:
        if q.cmd=='record':
            out=make(q.weights.read_bytes(),read(q.measurement))
            with q.output.open('xb') as f:f.write(stable(out))
        elif q.cmd=='verify':
            rec=read(q.receipt);verify(rec)
            if sha(q.weights.read_bytes())!=rec['weights_sha256']:raise ValueError('weights hash differs')
            out={'verified':True,'receipt_sha256':rec['receipt_sha256']}
        else:out=compare(read(q.left),read(q.right))
        sys.stdout.write(stable(out).decode())
    except (OSError,TypeError,ValueError) as e:a.exit(2,str(e)+'\n')
if __name__=='__main__':main()
