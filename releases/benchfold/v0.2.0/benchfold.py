import csv, sys, json, hashlib, math, statistics as st
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
COLS=('bill_length_mm','bill_depth_mm','flipper_length_mm','body_mass_g')
def enc(v): return json.dumps(v,sort_keys=True,indent=2,allow_nan=False)+'\n'
def sha(b): return hashlib.sha256(b).hexdigest()
def load(p):
 rows={2007:[],2008:[],2009:[]}
 with p.open() as f:
  for r in csv.DictReader(f):
   if any(r[k]=='NA' for k in COLS): continue
   x=[float(r[k]) for k in COLS]
   if any(not math.isfinite(v) or v<=0 for v in x) or r['species'] not in ('Adelie','Chinstrap','Gentoo'):raise ValueError('invalid morphology record')
   rows[int(r['year'])].append((x,r['species']))
 return rows
def fit(r,k):
 s=[round(st.pstdev(a),9) for a in zip(*(x for x,y in r))]
 return dict(k=k,scale=s,centroids={y:[round(st.mean(a),9) for a in zip(*(x for x,t in r if t==y))] for y in sorted(set(t for x,t in r))})
def predict(m,x):
 if len(x)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in x):raise ValueError('four positive finite measurements required')
 k=m['k']
 return min(m['centroids'],key=lambda y:(sum(((x[j]-m['centroids'][y][j])/m['scale'][j])**2 for j in k),y))
def score(m,r):return sum(predict(m,x)==y for x,y in r)
def train(p,out):
 r=load(p)
 if sum(map(len,r.values()))!=342:raise ValueError('unexpected frozen source')
 kinds={'bill':[0,1],'all':[0,1,2,3],'size':[2,3]}
 dev={k:score(fit(r[2007],v),r[2008]) for k,v in kinds.items()}
 chosen=min(dev,key=lambda k:(-dev[k],len(kinds[k]),k))
 allr=r[2007]+r[2008]
 mods={k:fit(allr,v) for k,v in kinds.items()}
 w=dict(attribution=AUTHOR,chosen=chosen,models=mods,features=list(COLS))
 ymaj=st.mode(y for x,y in allr)
 ev=dict(source_sha256=sha(p.read_bytes()),counts={y:len(rs) for y,rs in r.items()},development=dev,selected=chosen,holdout={k:score(m,r[2009]) for k,m in mods.items()},majority=sum(y==ymaj for x,y in r[2009]),holdout_sha256=sha(enc(r[2009]).encode()))
 ex=[x for x,y in r[2009][:8]]
 out.mkdir()
 for n,v in [('weights',w),('evaluation',ev),('example',ex),('example-result',[predict(mods[chosen],x) for x in ex])]:
  (out/(n+'.json')).write_text(enc(v))
 return ev
def main(a):
 try:
  if len(a)==4 and a[1]=='train':print(enc(train(Path(a[2]),Path(a[3]))),end='')
  elif len(a)==4 and a[1]=='predict':
   w=json.loads(Path(a[2]).read_text())
   if w['attribution']!=AUTHOR or tuple(w['features'])!=COLS:raise ValueError('weights identity mismatch')
   x=json.loads(Path(a[3]).read_text())
   print(enc([predict(w['models'][w['chosen']],v) for v in x]),end='')
  else:raise ValueError('train CSV OUTPUT_DIR or predict WEIGHTS INPUT_JSON')
  return 0
 except (OSError,ValueError,ArithmeticError,KeyError,TypeError) as e: print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main(sys.argv))

