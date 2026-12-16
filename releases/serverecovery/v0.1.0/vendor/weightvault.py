"""WeightVault: portable verified safetensors checkpoints and offline replay."""
import argparse,csv,datetime as dt,hashlib,io,json,math
from pathlib import Path
import re,statistics as st,struct,sys,zipfile
A='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
MODES=('global','type','weekend','hour')
KINDS=('link','photo','status','video')
def enc(x):return json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n'
def h(b):return hashlib.sha256(b).hexdigest()
def write(p,v):p.write_text(enc(v),encoding='utf8')
def load(p):
 if p.stat().st_size>2_000_000:raise ValueError('JSON too large')
 return json.loads(p.read_bytes())
def tensor(v):
 if not 1<=len(v)<=1000 or any(type(x) not in (float,int) or not math.isfinite(x) for x in v):raise ValueError('invalid F64 weights')
 a=struct.pack('<'+'d'*len(v),*v)
 j=json.dumps({'coefficients':{'dtype':'F64','shape':[len(v)],'data_offsets':[0,len(a)]}},separators=(',',':')).encode()
 j+=b' '*((-len(j))%8)
 return struct.pack('<Q',len(j))+j+a
def decode(b):
 if not 24<=len(b)<=24000:raise ValueError('invalid tensor file size')
 n=struct.unpack('<Q',b[:8])[0]
 if not 2<=n<=2048 or 8+n>=len(b):raise ValueError('invalid tensor header length')
 x=json.loads(b[8:8+n]); a=b[8+n:]
 if not isinstance(x,dict) or set(x)!={'coefficients'} or x['coefficients']!={'dtype':'F64','shape':[len(a)//8],'data_offsets':[0,len(a)]} or len(a)%8:raise ValueError('unsupported tensor or offsets')
 v=struct.unpack('<'+'d'*(len(a)//8),a)
 if any(not math.isfinite(x) for x in v):raise ValueError('invalid tensor value')
 return v
def key(k,m,d,q):
 if m=='type':return k
 return f'{k}:{q if m=="weekend" else d//6}'
def trained(rows):
 per={'global':[r[4] for r in rows]}
 for _,k,d,q,v in rows:
  per.setdefault(k,[]).append(v)
  for m in ('weekend','hour'):per.setdefault(m+'|'+key(k,m,d,q),[]).append(v)
 return {k:st.median(v) for k,v in per.items() if len(v)>=12}
def value(w,m,k,d,q):
 if k not in KINDS or type(d) is not int or not 0<=d<=23 or type(q) is not bool:raise ValueError('invalid post features')
 if m=='global':return w['global']
 return w.get(m+'|'+key(k,m,d,int(q)),w.get(k,w['global']))
def rows(p):
 if p.stat().st_size>10_000_000:raise ValueError('archive too large')
 raw=p.read_bytes()
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  fs=[x for x in z.infolist() if x.filename.rsplit('/',1)[-1].casefold()=='live_20210128.csv']
  if len(fs)!=1 or fs[0].file_size>3_000_000:raise ValueError('unexpected UCI CSV member')
  a=z.read(fs[0])
 r=csv.DictReader(io.StringIO(a.decode('utf-8-sig')))
 out=set()
 for x in r:
  d=dt.datetime.strptime(x['status_published'],'%m/%d/%Y %H:%M')
  k=x['status_type'];v=int(x['num_reactions'])
  if k not in KINDS or not 0<=v<=100_000:raise ValueError('unexpected published row')
  out.add((d,k,d.hour,int(d.weekday()>=5),v))
 return h(raw),h(a),sorted(out)
def evalr(rows,w):
 return {m:round(st.mean(abs(v-(w['global'] if m=='global' else value(w,m,k,d,bool(q)))) for _,k,d,q,v in rows),8) for m in MODES}
def qualify(p):
 files={'model.safetensors','weights.json','schema.json','evaluation.json'}
 m=load(p/'manifest.json')
 if m.get('schema')!='weightvault.manifest.v1' or m.get('attribution')!=A or set(m['files'])!=files:raise ValueError('unsupported manifest')
 dr={}
 for k in sorted(files):
  f=p/k
  if f.is_symlink() or f.stat().st_size>2_000_000:raise ValueError('unsupported file')
  b=f.read_bytes()
  if m['files'][k]!={'sha256':h(b),'bytes':len(b)}:raise ValueError('checkpoint integrity mismatch: '+k)
  dr[k]=b
 x=json.loads(dr['schema.json']);vals=decode(dr['model.safetensors'])
 if x['attribution']!=A or x['mode'] not in MODES or x['schema']!='weightvault.model.v1' or len(x['keys'])!=len(vals) or len(set(x['keys']))!=len(vals) or 'global' not in x['keys'] or any(not isinstance(k,str) or not re.fullmatch(r'[a-z]+(?:\|[a-z]+:[0-9]+)?',k) for k in x['keys']):
  raise ValueError('invalid serialized model metadata')
 j=json.loads(dr['weights.json'])
 if j!={'attribution':A,'keys':x['keys'],'mode':x['mode'],'weights':list(vals)}:raise ValueError('JSON and safetensors weights diverge')
 return m,x,dict(zip(x['keys'],vals))
def predict(p,arr):
 _,x,w=qualify(p)
 if not isinstance(arr,list) or not 1<=len(arr)<=1000:raise ValueError('batch expected')
 out=[]
 for a in arr:
  if not isinstance(a,dict) or set(a)!={'type','hour','weekend'}:raise ValueError('unknown feature')
  out.append({'historical_reference_reactions':value(w,x['mode'],a['type'],a['hour'],a['weekend'])})
 return {'model':x['mode'],'rows':out}
def train(src,out):
 pin,inner,r=rows(src)
 days=sorted({x[0].date() for x in r})
 cut1,cut2=days[int(len(days)*.65)],days[int(len(days)*.8)]
 a=[x for x in r if x[0].date()<cut1];b=[x for x in r if cut1<=x[0].date()<cut2];c=[x for x in r if x[0].date()>=cut2]
 if min(map(len,(a,b,c)))<50:raise ValueError('insufficient records')
 w=trained(a);de=evalr(b,w);mode=min(MODES,key=lambda m:(de[m],MODES.index(m)))
 w=trained(a+b);te=evalr(c,w)
 e={'source_sha256':pin,'member_sha256':inner,'train':len(a),'development':len(b),'heldout':len(c),
    'development_from':str(cut1),'holdout_from':str(cut2),'selected':mode,'development_mae':de,'heldout_mae':te,
    'holdout_sha256':h(enc([(t.isoformat(),k,d,q,v) for t,k,d,q,v in c]).encode())}
 out.mkdir()
 (out/'model.safetensors').write_bytes(tensor(list(v for k,v in sorted(w.items()))))
 write(out/'weights.json',{'attribution':A,'keys':sorted(w),'weights':list(v for k,v in sorted(w.items())),'mode':mode})
 write(out/'schema.json',{'schema':'weightvault.model.v1','attribution':A,'mode':mode,'keys':sorted(w)})
 write(out/'evaluation.json',e)
 write(out/'manifest.json',{'schema':'weightvault.manifest.v1','attribution':A,'files':{k:{'sha256':h((out/k).read_bytes()),'bytes':(out/k).stat().st_size} for k in ('model.safetensors','weights.json','schema.json','evaluation.json')}})
 ex=[{'type':k,'hour':d,'weekend':bool(q)} for _,k,d,q,v in c[:12]]
 write(out/'example.json',ex);write(out/'example-result.json',predict(out,ex))
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='mode',required=True)
 for mode in ('train','verify','predict'):
  a=s.add_parser(mode);a.add_argument('input',type=Path)
  if mode=='train':a.add_argument('out',type=Path)
  if mode=='predict':a.add_argument('cases',type=Path)
 z=p.parse_args()
 try:
  if z.mode=='train':x=train(z.input,z.out)
  elif z.mode=='predict':x=predict(z.input,load(z.cases))
  else:
   m,t,w=qualify(z.input);x={'status':'verified','weights':len(w),'mode':t['mode']}
  print(enc(x),end='');return 0
 except (ValueError,TypeError,KeyError,OSError,ArithmeticError,struct.error,zipfile.BadZipFile) as e: print(f'WeightVault: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

