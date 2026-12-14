"""Reproduce TrialStamp receipts using the real historical UCI Forest Fires dataset."""
import argparse,csv,io,math,statistics,zipfile
from pathlib import Path
import trialstamp as t
PIN='abd40d6142b5e30fea73ff7292f91dcdd8b64bf3b3f36e20f96c37f5d14f06fb'
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
F=('FFMC','DMC','DC','ISI','temp','RH','wind','rain')
def num(x):
    if type(x) not in (int,float) or not -1e5<=x<=1e5:raise ValueError('invalid finite weather reading')
    return x
def get(x):
    if type(x) is not dict or set(x)!=set(F):raise ValueError('expected exactly eight recorded weather measurements')
    return [num(x[k]) for k in F]
def varstats(rows):
    cols=list(zip(*[r[1] for r in rows]))
    return [statistics.fmean(c) for c in cols],[max(1e-6,statistics.pstdev(c)) for c in cols]
def vec(m,s,x):return [1]+[(a-b)/c for a,b,c in zip(x,m,s)]
def train(rows,reg):
    means,scales=varstats(rows)
    ar=[vec(means,scales,r[1]) for r in rows]; ys=[math.log1p(r[2]) for r in rows]; n=len(ar[0])
    a=[[math.fsum(x[i]*x[j] for x in ar)+(reg if i==j and i else 0) for j in range(n)]+[math.fsum(x[i]*y for x,y in zip(ar,ys))] for i in range(n)]
    for j in range(n):
        i=max(range(j,n),key=lambda k:abs(a[k][j]));a[j],a[i]=a[i],a[j]
        d=a[j][j]
        if abs(d)<1e-12:raise ValueError('singular matrix')
        a[j]=[v/d for v in a[j]]
        for k in range(n):
            if k!=j:
                d=a[k][j];a[k]=[x-d*y for x,y in zip(a[k],a[j])]
    return dict(format='trialstamp-area-ridge-v1',creator=CREDIT,fields=list(F),regularization=reg,means=means,scales=scales,coef=[round(x[-1],12) for x in a])
def predict(w,x):
    v=get(x)
    if type(w) is not dict or w.get('format')!='trialstamp-area-ridge-v1' or w.get('creator')!=CREDIT or w.get('fields')!=list(F):
        raise ValueError('invalid area model')
    if any(type(w.get(k)) is not list or len(w[k])!=n for k,n in [('means',8),('scales',8),('coef',9)]) or any(num(q)<=0 for q in w['scales']):
        raise ValueError('invalid weights or scales')
    return round(math.expm1(max(0,min(20,math.fsum(a*num(b) for a,b in zip(vec(w['means'],w['scales'],v),w['coef']))))),10)
def guarded(path):
    raw=Path(path).read_bytes()
    if t.sha(raw)!=PIN:raise ValueError('wrong original source checksum')
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        rows=list(csv.DictReader(io.StringIO(z.read('forestfires.csv').decode('ascii'))))
    if len(rows)!=517:raise ValueError('bad historical data rows')
    seen=set();items=[]
    for q in rows:
        x,y=int(q['X']),int(q['Y']); v=get({k:float(q[k]) for k in F});a=float(q['area'])
        if not (1<=x<=9 and 1<=y<=9 and 0<=a<=1e5):raise ValueError('invalid historical row')
        items.append(((x,y),v,a))
    withheld={tuple(r[1]) for r in items if r[0][0]>=7}
    develop={tuple(r[1]) for r in items if r[0][0]==6}
    return ([r for r in items if r[0][0]<6 and tuple(r[1]) not in withheld|develop],
            [r for r in items if r[0][0]==6 and tuple(r[1]) not in withheld],[r for r in items if r[0][0]>=7])
def measure(vals,rows):
    return {'area_mae_ha':round(math.fsum(abs(x-r[2]) for x,r in zip(vals,rows))/len(rows),8),
            'log_area_mae':round(math.fsum(abs(math.log1p(x)-math.log1p(r[2])) for x,r in zip(vals,rows))/len(rows),8)}
def apply(w,rs):return [predict(w,dict(zip(F,r[1]))) for r in rs]
def run(path):
    tr,dev,te=guarded(path)
    regs=(0.1,1,10,100)
    dev_scores={str(k):measure(apply(train(tr,k),dev),dev)['log_area_mae'] for k in regs}
    selected=min(regs,key=lambda k:dev_scores[str(k)])
    w=train(tr+dev,selected)
    median=statistics.median(r[2] for r in tr+dev)
    b=dict(format='trialstamp-area-median-v1',creator=CREDIT,area_ha=median)
    aids=dict(dataset_sha256=PIN,cohort_sha256=t.sha(t.stable(te)),metric='MAE log1p(area)',unit='log1p(hectares)',direction='lower',rows=len(te))
    outcomes={ 'ridge':measure(apply(w,te),te), 'median':measure([median]*len(te),te) }
    r,bline=[{**aids,'recipe':k,'value':outcomes[k]['log_area_mae']} for k in ('ridge','median')]
    lr,br=t.make(t.stable(w),r),t.make(t.stable(b),bline)
    ev=dict(dataset_sha256=PIN,cohort_sha256=aids['cohort_sha256'],rows=dict(fit=len(tr),development=len(dev),test=len(te)),dev_log_mae=dev_scores,selected_regularization=selected,outcomes=outcomes,test_x=[7,8,9],discussion='retrospective, same forest, not a forecast warning')
    ex=dict(zip(F,te[0][1]))
    return {'weights':w,'baseline-weights':b,'evaluation':ev,'example':ex,'example-result':{'area_ha':predict(w,ex)},'ridge-measurement':r,'median-measurement':bline,'ridge-receipt':lr,'median-receipt':br,'comparison':t.compare(br,lr)}
def main():
    p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
    q=s.add_parser('train');q.add_argument('source');q.add_argument('out',type=Path)
    q=s.add_parser('predict');q.add_argument('weights');q.add_argument('input')
    a=p.parse_args()
    try:
        if a.cmd=='train':
            results=run(a.source);a.out.mkdir()
            for k,v in results.items():(a.out/(k+'.json')).write_bytes(t.stable(v))
        else:print(t.stable({'area_ha':predict(t.read(a.weights),t.read(a.input))}).decode(),end='')
    except (ValueError,TypeError,OSError,KeyError,zipfile.BadZipFile) as e:p.exit(2,str(e)+'\n')
if __name__=='__main__':main()
