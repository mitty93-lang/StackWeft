"""Train and evaluate a portable forest on exact original gesture features."""
import argparse,csv,hashlib,io,json,math,re,statistics,zipfile
from pathlib import Path
from collections import Counter
PIN='58e7259cf700fa5001ade8983bea853508c529ede030e97e76decb9952352693'
CREDIT='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def features(x):
 if type(x) is not list or len(x)!=32 or any(type(y) not in (int,float) or not math.isfinite(y) or abs(y)>100 for y in x):raise ValueError('expected 32 finite motion features')
 return x
def dataset(p):
 if sha(p.read_bytes())!=PIN:raise ValueError('unexpected UCI archive digest')
 d={}
 with zipfile.ZipFile(p) as z:
  for f in sorted(x for x in z.namelist() if re.fullmatch('[abc][123]_va3.csv',x)):
   r=csv.reader(io.StringIO(z.read(f).decode('ascii')));h=next(r)
   if len(h)!=33 or h[-1]!='Phase':raise ValueError('source schema drift')
   d[f[:2]]=[(features([float(y) for y in x[:-1]]),x[-1].strip()) for x in r if x]
 return d
def score(m,x):
 features(x); n=Counter()
 for t in m['trees']:
  i=0
  while t[i][0]>=0:
   f,v,a,b=t[i];i=a if x[f]<=v else b
  for y,w in enumerate(t[i][1]):n[y]+=w
 return m['labels'][max(range(len(m['labels'])),key=lambda j:(n[j],-j))]
def metrics(y,p,labels):
 r={}
 for l in labels:
  n=sum(x==l for x in y); tp=sum(a==b==l for a,b in zip(y,p)); fp=sum(a!=l and b==l for a,b in zip(y,p))
  r[l]={'support':n,'tp':tp,'fp':fp,'recall':round(tp/max(n,1),8),'f1':round(2*tp/max(n+tp+fp,1),8)}
 return {'correct':sum(a==b for a,b in zip(y,p)),'rows':len(y),'macro_f1':round(sum(v['f1'] for v in r.values())/len(r),8),'phases':r}
def fit(source,out):
 from sklearn.ensemble import ExtraTreesClassifier
 from sklearn import __version__
 d=dataset(source)
 a=[row for k,v in d.items() if not k.startswith('c') for row in v];z=[row for k,v in d.items() if k.startswith('c') for row in v]
 x,y=zip(*a);forest=ExtraTreesClassifier(n_estimators=36,max_depth=9,min_samples_leaf=5,class_weight='balanced',n_jobs=1,random_state=20261215);forest.fit(x,y)
 labels=forest.classes_.tolist()
 trees=[]
 for o in forest.estimators_:
  t=o.tree_;trees.append([[int(f),float(t.threshold[i]),int(t.children_left[i]),int(t.children_right[i])] if f>=0 else [-1,[round(float(w),12) for w in t.value[i][0]]] for i,f in enumerate(t.feature)])
 m={'schema':'stackweft.phasedesk.forest.v1','attribution':CREDIT,'labels':labels,'trees':trees}
 majority=Counter(y).most_common(1)[0][0]
 report={'source_sha256':PIN,'sklearn':__version__,'fit_rows':len(a),'heldout_rows':len(z),'fit_clip_count':sum(k[0]!='c' for k in d),'fit_participant_count':2,'heldout_clip_count':sum(k[0]=='c' for k in d),'heldout_participant_count':1,'heldout_sha256':sha(enc(z)),'slices':{}}
 native=forest.predict([i for i,_ in z]).tolist()
 if native!=[score(m,i) for i,_ in z]:raise ValueError('portable prediction differs')
 for k,v in [('all',z)]+[(f'heldout-clip-{i+1}',v) for i,v in enumerate(v for k,v in d.items() if k.startswith('c'))]:
  x0,y0=zip(*v);report['slices'][k]={'model':metrics(y0,[score(m,i) for i in x0],labels),'majority':metrics(y0,[majority]*len(v),labels)}
 out.mkdir(exist_ok=True)
 for n,v in [('weights',m),('evaluation',report),('example',example(d))]:
  (out/(n+'.json')).write_bytes(enc(v))
def example(d):
 # Aggregate fixed, non-overlapping archived feature windows; no row-level vectors.
 z=d['c1'][:200]
 return [{'id':f'case-{i//10+1:04}', 'features':[round(statistics.median(col),5) for col in zip(*(x for x,_ in z[i:i+10]))]} for i in range(0,len(z),10)]

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('file',type=Path);p.add_argument('out',type=Path);a=p.parse_args();fit(a.file,a.out)
