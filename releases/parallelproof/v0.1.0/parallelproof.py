"""ParallelProof: aligned multilingual test collections and language QA."""
import argparse,collections,hashlib,json,math,re,sys,tarfile,unicodedata
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
LANG=('bos_Latn','ces_Latn','hrv_Latn','pol_Latn','slk_Latn','slv_Latn')
def enc(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 if p.stat().st_size>5_000_000:raise ValueError('input too large')
 return json.loads(p.read_bytes())
def source(p):
 if p.stat().st_size>50_000_000:raise ValueError('unexpected archive size')
 out={}
 with tarfile.open(p,'r:gz') as z:
  files=z.getmembers()
  for split in ('dev','devtest'):
   items={}
   for l in LANG:
    name=f'{l}.{split}';match=[f for f in files if f.name.rsplit('/',1)[-1]==name and f.name.rstrip('/').split('/')[-2]==split]
    if len(match)!=1 or not match[0].isfile() or match[0].size>1_000_000:raise ValueError('ambiguous or missing locale member: '+name)
    b=z.extractfile(match[0]).read()
    rows=b.decode('utf-8').splitlines()
    items[l]=(sha(b),rows)
   size=len(next(iter(items.values()))[1])
   if not 500<=size<=2000 or any(len(v)!=size or not all(t.strip() for t in v) for _,v in items.values()):raise ValueError('bad alignment count')
   out[split]=items
 return sha(p.read_bytes()),out
def norm(s):
 if not isinstance(s,str) or not s.strip() or len(s)>10000 or '\n' in s or '\r' in s:raise ValueError('nonempty single segment required')
 return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def features(s):
 a=''.join(c if c.isalpha() else ' ' for c in norm(s))
 a=' '.join(a.split());f=set(a)
 return f,{a[i:i+3] for i in range(len(a)-2)}
def learn(rows,m,cap):
 counts={l:collections.Counter() for l in LANG};joined=collections.Counter()
 for l,t in rows:
  f=features(t)[m];counts[l].update(f);joined.update(f)
 terms=sorted((t for t,v in joined.items() if v>=4),key=lambda t:(-joined[t],t))[:cap]
 return {'mode':m,'author':AUTHOR,'counts':{t:[counts[l][t] for l in LANG] for t in terms},
  'denominators':[len(terms)+sum(counts[l][t] for t in terms) for l in LANG]}
def pred(t,w):
 if w['author']!=AUTHOR or w['mode'] not in (0,1) or len(w['denominators'])!=len(LANG):raise ValueError('invalid weights')
 f=sorted(features(t)[w['mode']]&w['counts'].keys())
 if not f:return {'label':None,'matched':0}
 scores=[math.fsum(math.log((1+w['counts'][x][i])/d) for x in f) for i,d in enumerate(w['denominators'])]
 return {'label':LANG[max(range(len(LANG)),key=lambda i:(scores[i],-i))],'matched':len(f)}
def score(rows,w):
 mat={l:collections.Counter() for l in LANG}
 for l,t in rows:mat[l][pred(t,w)['label'] or 'abstain']+=1
 return {'rows':len(rows),'right':sum(mat[l][l] for l in LANG),'by_locale':{l:dict(mat[l]) for l in LANG}}
def audit(rows,manifest=None):
 if not isinstance(rows,list) or not 1<=len(rows)<=20000:raise ValueError('bad collection size')
 seen=set();found={}
 for r in rows:
  if not isinstance(r,dict) or set(r)!={'id','segments'} or type(r['id']) is not int or r['id']<1 or r['id'] in seen:raise ValueError('invalid or duplicate alignment ID')
  i=r['id'];seen.add(i);seg=r['segments']
  if not isinstance(seg,dict) or set(seg)!=set(LANG):raise ValueError('missing or unknown locale for '+str(i))
  # Preserve original bytes in the manifest; normalization operates only in features.
  for s in seg.values():norm(s)
  found[str(i)]={l:sha(t.encode()) for l,t in seg.items()}
 if manifest is not None and manifest!={'locales':list(LANG),'rows':found,'schema':'parallelproof.collection.v1'}:raise ValueError('collection segment digest or rows differ')
 return {'schema':'parallelproof.collection.v1','locales':list(LANG),'rows':found}
def train(p,out):
 h,data=source(p);a=data['dev'];b=data['devtest'];n=len(a[LANG[0]][1]);k=len(b[LANG[0]][1])
 def flat(d,ix):return [(l,d[l][1][i]) for i in ix for l in LANG]
 fi=flat(a,[i for i in range(n) if i%5]);va=flat(a,range(0,n,5))
 seen={norm(t) for _,t in flat(a,range(n))}
 eligible=[i for i in range(k) if all(norm(b[l][1][i]) not in seen for l in LANG)]
 te=flat(b,eligible)
 v=[score(va,learn(fi,m,2500)) for m in (0,1)]
 selected=max(range(2),key=lambda j:(v[j]['right'],-j))
 models=[learn(flat(a,range(n)),m,2500) for m in (0,1)]
 rows=[{'id':j+1,'segments':{l:b[l][1][j] for l in LANG}} for j in range(6)]
 m=audit(rows);w=models[selected]
 ev={'source_sha256':h,'source_members':{k:{l:v[0] for l,v in x.items()} for k,x in data.items()},'training_rows':len(fi),'development_rows':len(va),'refit_rows':len(fi)+len(va),
  'holdout_rows':len(te),'heldout_sha256':sha(enc(te).encode()),'selected':selected,'development_metrics':v,'heldout_metrics':[score(te,x) for x in models],'majority_right':len(eligible),'aligned_groups_excluded_exact_overlap':k-len(eligible)}
 out.mkdir()
 for n,x in [('weights',w),('evaluation',ev),('fixture',rows),('fixture-manifest',m),('fixture-result',[pred(x['segments'][l],w) for x in rows for l in LANG])]:
  (out/(n+'.json')).write_text(enc(x),encoding='utf-8')
 return ev
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='mode',required=True)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('extract');a.add_argument('archive',type=Path);a.add_argument('split',choices=('dev','devtest'));a.add_argument('--limit',type=int,default=6)
 a=s.add_parser('pin');a.add_argument('collection',type=Path)
 a=s.add_parser('verify');a.add_argument('collection',type=Path);a.add_argument('manifest',type=Path)
 a=s.add_parser('qualify');a.add_argument('collection',type=Path);a.add_argument('manifest',type=Path);a.add_argument('weights',type=Path)
 z=p.parse_args()
 try:
  if z.mode=='train':x=train(z.source,z.out)
  elif z.mode=='extract':
   _,d=source(z.archive);v=d[z.split];n=len(v[LANG[0]][1])
   if not 1<=z.limit<=n:raise ValueError('invalid extraction size')
   x=[{'id':i+1,'segments':{l:v[l][1][i] for l in LANG}} for i in range(z.limit)];audit(x)
  else:
   r=read(z.collection);m=audit(r,read(z.manifest) if z.mode!='pin' else None)
   if z.mode=='pin':x=m
   elif z.mode=='verify':x={'rows':len(r),'locales':len(LANG),'status':'exact'}
   else:
    w=read(z.weights);x=[pred(j['segments'][l],w) for j in r for l in LANG]
  print(enc(x),end='');return 0
 except (ValueError,TypeError,KeyError,OSError,ArithmeticError,tarfile.TarError) as e:print(f'ParallelProof: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

