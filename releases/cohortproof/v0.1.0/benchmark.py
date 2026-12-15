"""Research-only aggregate risk validation on one immutable published historical corpus."""
import argparse,hashlib,io,json,math,sys,zipfile
from pathlib import Path

CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='56c885f84457f6680f8438f02bfcdac9579323d8a94465ee5f26e32baa727602'
KIND='cohortproof.linear.v1'
def sha(x):return hashlib.sha256(x).hexdigest()
def dump(x):return (json.dumps(x,allow_nan=False,sort_keys=True,indent=2)+'\n').encode()
def features(xs):
    # Explicit whitelist. No gender, age, education, relationship status, credit limit or identity.
    s=xs[0:6]; bills=xs[6:12]; paid=xs[12:18]
    lim=lambda z,a,b:max(a,min(b,z))
    return [lim(s[0],-2,9),max(s),sum(v>=2 for v in s),sum(max(v,0) for v in s)/6,
       sum(max(0,v) for v in paid)/(sum(max(0,v) for v in bills)+1000),
       math.log1p(sum(max(0,v) for v in bills)/6),math.log1p(sum(max(0,v) for v in paid)/6),
       math.log1p(max(0,bills[0])),math.log1p(max(0,paid[0])),
       lim((bills[0]-bills[-1])/(abs(bills[-1])+1000),-10,10)]
def corpus(p):
    b=p.read_bytes()
    if sha(b)!=PIN:raise ValueError('source archive SHA-256 mismatch')
    import xlrd
    with zipfile.ZipFile(io.BytesIO(b)) as z:
      files=[n for n in z.namelist() if n.endswith('.xls') and not n.startswith('__MACOSX')]
      if len(files)!=1:raise ValueError('archive schema')
      d=xlrd.open_workbook(file_contents=z.read(files[0])).sheet_by_index(0)
    if (d.nrows,d.ncols)!=(30002,25):raise ValueError('expected 30000 unique historical accounts')
    accounts=set()
    out={k:[] for k in ('fit','dev','heldout')}
    for i in range(2,d.nrows):
       a=d.row_values(i)
       j=int(a[0])
       if j in accounts or a[24] not in (0,1):raise ValueError('duplicate account or invalid outcome')
       accounts.add(j)
       # Published row key is used only to partition independent records, never as a feature or report ID.
       n=int(sha(('cohortproof-v1:'+str(j)).encode())[:12],16)%100
       group='fit' if n<65 else 'dev' if n<80 else 'heldout'
       out[group].append((features(a[6:24]),int(a[24])))
    return out
def row_score(m,x):
    s=m['intercept']+sum(c*(a-b)/v for a,b,v,c in zip(x,m['means'],m['scales'],m['coefficients']))
    return 1/(1+math.exp(-max(-40,min(40,s))))
def model_check(m):
    if m['schema']!=KIND or m['attribution']!=CREDIT or m['source_sha256']!=PIN:raise ValueError('unsupported model or source')
    if not math.isfinite(m['intercept']) or any(len(m[k])!=10 or not all(math.isfinite(x) for x in m[k]) for k in ['means','scales','coefficients']) or min(m['scales'])<=0:raise ValueError('bad model parameters')
    return m
def cohort(rows,m,base,prior):
    from sklearn.metrics import average_precision_score,roc_auc_score
    groups={'all':list(rows),'recent-delay':[(x,y) for x,y in rows if x[0]>=2],'no-recent-delay':[(x,y) for x,y in rows if x[0]<2]}
    result={}
    for key,g in groups.items():
       actual=[y for x,y in g]
       xall=[(a,b) for a,b in g]
       vals={'model':[row_score(m,x) for x,y in xall],
       'latest-delay-only':[row_score(base,x) for x,y in xall],
       'historical-prevalence':[prior for x,y in xall]}
       r={'rows':len(actual),'defaults':sum(actual),'actual_rate':round(sum(actual)/len(actual),9)}
       for k,v in vals.items():
          r[k]={'brier':round(sum((a-b)**2 for a,b in zip(v,actual))/len(actual),9),'mean_probability':round(sum(v)/len(v),9),
          'roc_auc':round(float(roc_auc_score(actual,v)),9),'average_precision':round(float(average_precision_score(actual,v)),9)}
       result[key]=r
    return result
def fit(ds):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    train=ds['fit']; dev=ds['dev']
    a,y=zip(*train);xx=np.array(a);yy=np.array(y)
    best=None
    for reg in [.03,.1,.3,1.,3.]:
       s=StandardScaler().fit(xx);f=LogisticRegression(C=reg,solver='liblinear',max_iter=1200,random_state=293).fit(s.transform(xx),yy)
       out={'schema':KIND,'source_sha256':PIN,'attribution':CREDIT,'means':s.mean_.tolist(),'scales':s.scale_.tolist(),'coefficients':f.coef_[0].tolist(),'intercept':float(f.intercept_[0])}
       score=sum((row_score(out,x)-k)**2 for x,k in dev)/len(dev)
       if best is None or score<best[0]:best=(score,out,reg)
    ss=StandardScaler().fit(xx[:,[0]]);base=LogisticRegression(C=1.,solver='liblinear',max_iter=1200,random_state=293).fit(ss.transform(xx[:,[0]]),yy)
    base={'schema':KIND,'source_sha256':PIN,'attribution':CREDIT,'means':ss.mean_.tolist()+[0.]*9,'scales':ss.scale_.tolist()+[1.]*9,'coefficients':base.coef_[0].tolist()+[0.]*9,'intercept':float(base.intercept_[0])}
    return {'candidate':best[1],'latest_delay_baseline':base,'prior_from_fit':float(np.mean(yy)),'chosen_reg':best[2]}
def evaluate(ds,w):
    m=model_check(w['candidate']);base=model_check(w['latest_delay_baseline']);prior=w['prior_from_fit']
    r={'source_sha256':PIN,'credit':CREDIT,'partitions':{k:len(v) for k,v in ds.items()},'heldout_population_sha256':sha(dump(ds['heldout'])),
       'development':cohort(ds['dev'],m,base,prior),'heldout':cohort(ds['heldout'],m,base,prior)}
    import numpy as np
    x=np.array([q for q,_ in ds['heldout']]); y=np.array([y for _,y in ds['heldout']])
    def scores(p):
        n=p['intercept']+(x-np.array(p['means']))/np.array(p['scales'])@np.array(p['coefficients'])
        return 1/(1+np.exp(-np.clip(n,-40,40)))
    pm,pb=scores(m),scores(base)
    delta=float(np.max(np.abs(pm-np.array([row_score(m,z) for z in x]))))
    if delta>1e-12:raise ValueError('independent vector inference parity')
    d=(pb-y)**2-(pm-y)**2
    g=np.random.default_rng(9301)
    boot=np.array([d[g.integers(0,len(d),size=len(d))].mean() for n in range(1000)])
    interval=np.quantile(boot,[.025,.975])
    r['paired_brier_improvement']={'mean':round(float(d.mean()),9),'bootstrap_95_percent':[round(float(a),9) for a in interval],
      'resamples':1000,'assumption':'Historical account rows exchangeable; no external issuer or time generalization'}
    r['portable_vector_max_difference']=round(delta,13)
    a=r['heldout']['all'];r['brier_gate']={'threshold_relative_improvement':0.01,'pass':a['model']['brier']<=a['latest-delay-only']['brier']*.99}
    return r
def doctor(w,groups):
    m=model_check(w['candidate'])
    if not isinstance(groups,list) or not 1<=len(groups)<=10:raise ValueError('unsupported cohort fixture')
    out=[]
    for g in groups:
        if set(g)!={'cohort','rows','centroid'} or type(g['rows']) is not int or g['rows']<100 or g['cohort'] not in ('recent-delay','no-recent-delay'):raise ValueError('cohort fixture scope')
        if len(g['centroid'])!=10 or any(type(x) not in (int,float) or not math.isfinite(x) for x in g['centroid']):raise ValueError('invalid cohort fixture')
        out.append({'cohort':g['cohort'],'rows':g['rows'],'centroid_expression':round(row_score(m,g['centroid']),9)})
    return {'status':'numerical fixture only, not aggregate probability or individual score','cohorts':out}
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('analysis',choices=['fit','replay']);p.add_argument('archive',type=Path);p.add_argument('target',type=Path);a=p.parse_args()
 try:
    ds=corpus(a.archive)
    if a.analysis=='fit':
       w=fit(ds);a.target.mkdir(exist_ok=True)
       (a.target/'weights.json').write_bytes(dump(w))
       r=evaluate(ds,w);(a.target/'evaluation.json').write_bytes(dump(r))
       # The portable doctor fixture contains only cohort centroids, never individual financial trajectories.
       g=[[x for x,y in ds['dev'] if (x[0]>=2)==v] for v in [False,True]]
       sample=[{'cohort':name,'rows':len(v),'centroid':[round(sum(z)/len(v),9) for z in zip(*v)]} for name,v in zip(['no-recent-delay','recent-delay'],g)]
       (a.target/'centroids.json').write_bytes(dump(sample))
       (a.target/'centroid-result.json').write_bytes(dump(doctor(w,sample)))
    else:r=evaluate(ds,json.loads(a.target.read_bytes()))
    sys.stdout.buffer.write(dump(r));return 0
 except (KeyError,TypeError,ValueError,OSError,zipfile.BadZipFile) as e:
    print(f'cohortproof: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
