"""RoomWeave: audit saved signal surveys and assign room labels offline."""
import argparse,csv,io,json,math,re,statistics,sys
from pathlib import Path
ID='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
N=7
FEATURES=tuple('signal_'+str(i) for i in range(1,N+1))
ROOMS=(1,2,3,4)
class SurveyError(ValueError): pass
def read(path,limit=16*1024*1024):
    with open(path,'rb') as stream: data=stream.read(limit+1)
    if len(data)>limit:raise SurveyError('file exceeds size limit')
    return data
def vector(values):
    if not isinstance(values,(list,tuple)) or len(values)!=N or not all(type(x) in (float,int) and math.isfinite(x) and -120<=x<=0 for x in values):
        raise SurveyError('supply seven finite signal strengths between -120 and 0')
    return tuple(float(x) for x in values)
def parse(text):
    rows=csv.DictReader(io.StringIO(text))
    if tuple(rows.fieldnames or ()) not in (FEATURES,FEATURES+('room',)):
        raise SurveyError('expected columns '+','.join(FEATURES)+' with optional final room')
    out=[]
    for row in rows:
        try:
            if None in row or any(row[k] is None or not row[k].strip() for k in FEATURES):raise SurveyError('wrong column count or missing signal')
            x=vector([float(row[k]) for k in FEATURES])
            label=None
            if 'room' in row:
                if row['room'] not in ('1','2','3','4'):raise SurveyError('room must be 1, 2, 3 or 4')
                label=int(row['room'])
            out.append((x,label))
        except (ValueError,TypeError) as e:raise SurveyError(f'line {rows.line_num}: {e}') from e
        if len(out)>100000:raise SurveyError('row limit exceeded')
    if not out:raise SurveyError('missing data rows')
    return out
def audit(rows):
    groups={}
    for x,label in rows:groups.setdefault(x,[]).append(label)
    strength={name:{'minimum':min(x[j] for x,_ in rows),'median':statistics.median(x[j] for x,_ in rows),'maximum':max(x[j] for x,_ in rows)} for j,name in enumerate(FEATURES)}
    labeled={str(c):sum(y==c for _,y in rows) for c in ROOMS}
    return {'rows':len(rows),'distinct_vectors':len(groups),'duplicate_rows':len(rows)-len(groups),'contradictory_vectors':sum(len(set(v)-{None})>1 for v in groups.values()),'room_counts':labeled,'signals':strength}
def checked(m):
    if not isinstance(m,dict) or m.get('schema')!='roomweave.qda.v1' or tuple(m.get('features',()))!=FEATURES or tuple(m.get('rooms',()))!=ROOMS:
        raise SurveyError('invalid portable model schema')
    def numeric(v,n):
        return isinstance(v,list) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) and abs(x)<1e6 for x in v)
    for x in ('scale','center','minimum','maximum'):
        if not numeric(m.get(x),N):raise SurveyError('invalid preprocessing vectors')
    if min(m['scale'])<=0 or any(a>b for a,b in zip(m['minimum'],m['maximum'])):raise SurveyError('invalid support range')
    params=m.get('params')
    if not isinstance(params,list) or len(params)!=4:raise SurveyError('invalid class weights')
    for p in params:
        if not isinstance(p,dict) or not numeric(p.get('mean'),N) or not numeric([p.get('log_prior')],1):
            raise SurveyError('invalid class means/prior')
        chol=p.get('chol')
        if not isinstance(chol,list) or len(chol)!=N or any(not numeric(row,i+1) or row[-1]<=0 for i,row in enumerate(chol)):
            raise SurveyError('invalid Cholesky parameters')
    cut=m.get('cutoff')
    if not numeric([cut],1) or not .25<=cut<=1:raise SurveyError('invalid review threshold')
    return m
def scores(m,x,baseline=False):
    scaled=[(a-z)/v for a,z,v in zip(x,m['center'],m['scale'])]
    out=[]
    for p in m['params']:
        delta=[a-b for a,b in zip(scaled,p['mean'])]
        if baseline:
            out.append(-sum(v*v for v in delta));continue
        chol=p['chol']; sol=[]
        for i,row in enumerate(chol):
            sol.append((delta[i]-sum(a*b for a,b in zip(row[:-1],sol)))/row[i])
        out.append(p['log_prior']-sum(math.log(row[-1]) for row in chol)-.5*sum(v*v for v in sol))
    return out
def predict(m,x,baseline=False):
    x=vector(x); s=scores(m,x,baseline)
    maximum=max(s); k=s.index(maximum); total=sum(math.exp(z-maximum) for z in s)
    share=1/total
    outside=[n for n,v,lo,hi in zip(FEATURES,x,m['minimum'],m['maximum']) if v<lo-5 or v>hi+5]
    warnings=(['outside_training_support'] if outside else [])+(['weak_class_separation'] if not baseline and share<m['cutoff'] else [])
    return {'suggested_room':k+1,'accepted_room':None if warnings else k+1,'score_share':round(share,8),'outside_signals':outside,'review_reasons':warnings}
def batch(m,rows,baseline=False):
    for ix,(x,y) in enumerate(rows,1):
        yield {'row':ix,'reference_room':y,**predict(m,x,baseline)}
def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--weights',default=Path(__file__).parent/'verified-run/weights.json')
    sub=ap.add_subparsers(dest='cmd',required=True)
    for action in ('audit','label'):
        p=sub.add_parser(action);p.add_argument('input')
        if action=='label':p.add_argument('--baseline',action='store_true')
    a=ap.parse_args(argv)
    try:
        rows=parse(read(a.input).decode('utf-8-sig'))
        if a.cmd=='audit':print(json.dumps(audit(rows),sort_keys=True))
        else:
            m=checked(json.loads(read(a.weights)))
            for result in batch(m,rows,a.baseline):print(json.dumps(result,sort_keys=True))
        return 0
    except (ValueError,OSError) as exc:
        print(str(exc),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
