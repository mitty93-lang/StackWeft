"""Merge local disjoint shard statistics and score measured leaf-shape descriptors."""
import argparse,collections,csv,hashlib,io,json,math,re,sys,zipfile
from pathlib import Path
PIN='2313a70de450a8a6b81696174f52be1c037090af53b37c6a6313f11245e5fd4c'
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 if p.stat().st_size>5_000_000:raise ValueError('input exceeds limit')
 return p.read_bytes()
def get(p):return json.loads(read(p))
def vector(x):
 if type(x) is not list or len(x)!=64 or any(type(v) is not int or not 0<=v<=10**10 for v in x) or not any(x):raise ValueError('expected 64 nonnegative, nonzero-in-total fixed-point components')
 return x
def summarize(rows):
 if type(rows) is not list or not 1<=len(rows)<=10000:raise ValueError('invalid training shard size')
 seen=set();classes={}
 for r in rows:
  if set(r)!={'id','label','vector'} or not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,64}',r['id']) or r['id'] in seen or not re.fullmatch(r'[a-zA-Z0-9 _.-]{1,64}',r['label']):raise ValueError('invalid or duplicate row identity')
  seen.add(r['id']);v=vector(r['vector'])
  q=classes.setdefault(r['label'],[0,[0]*64]);q[0]+=1
  q[1]=[a+b for a,b in zip(q[1],v)]
 return {'ids':sorted(seen),'classes':classes}
def merge(shards):
 ids=set();cl={}
 for z in shards:
  if set(z)!={'ids','classes'} or type(z['ids']) is not list or not z['ids'] or len(z['ids'])!=len(set(z['ids'])) or any(not re.fullmatch(r'[a-zA-Z0-9_.:-]{1,64}',i) for i in z['ids']) or ids.intersection(z['ids']):raise ValueError('overlapping or malformed shard')
  if not z['classes'] or sum(x[0] for x in z['classes'].values())!=len(z['ids']):raise ValueError('shard counts do not match contribution IDs')
  ids.update(z['ids'])
  for k,v in z['classes'].items():
   if not re.fullmatch(r'[a-zA-Z0-9 _.-]{1,64}',k) or type(v[0]) is not int or v[0]<1 or len(v[1])!=64 or any(type(x) is not int or not 0<=x<=v[0]*10**10 for x in v[1]) or not any(v[1]):raise ValueError('invalid aggregate class')
   q=cl.setdefault(k,[0,[0]*64]);q[0]+=v[0];q[1]=[a+b for a,b in zip(q[1],v[1])]
 return {'attribution':ATTR,'classes':cl,'records':len(ids),'contribution_digest':sha(enc(sorted(ids)))}
def predict(w,x):
 if w.get('attribution')!=ATTR:raise ValueError('invalid model attribution')
 x=vector(x);a=sum(v*v for v in x);scores=[]
 for k,q in sorted(w['classes'].items()):
  v=q[1];b=sum(i*i for i in v)
  if len(v)!=64 or not b:raise ValueError('invalid centroid')
  scores.append((round(sum(i*j for i,j in zip(x,v))/math.sqrt(a*b),10),k))
 return {'neighbors':[{'label':k,'similarity':s} for s,k in sorted(scores,key=lambda q:(-q[0],q[1]))[:5]]}
def source(p):
 if p.stat().st_size>44_000_000 or sha(p.read_bytes())!=PIN:raise ValueError('source SHA-256 mismatch')
 with zipfile.ZipFile(p) as z:
  name='100 leaves plant species/data_Sha_64.txt';i=z.getinfo(name)
  if i.file_size>2_000_000:raise ValueError('shape file too large')
  r=csv.reader(io.StringIO(z.read(i).decode('ascii')))
  counts=collections.Counter();a=[];b=[]
  for row in r:
   if not row:continue
   k=row[0].strip();n=counts[k];counts[k]+=1
   v={'id':f'obs-{len(a)+len(b)}','label':k,'vector':[round(float(v)*10**8) for v in row[1:]]}
   (b if n%4==0 else a).append(v)
 if len(counts)!=100 or set(counts.values())!={16}:raise ValueError('unexpected original corpus layout')
 return a,b
def train(p,out):
 a,b=source(p);m=merge([summarize(a[i::4]) for i in range(4)])
 if m!=merge([summarize(a)]):raise ValueError('shard-composed model differs from single split')
 top=[predict(m,x['vector'])['neighbors'] for x in b]
 e={'train':len(a),'heldout':len(b),'heldout_sha256':sha(enc(b)),'top1':sum(x[0]['label']==r['label'] for x,r in zip(top,b)),'top5':sum(any(y['label']==r['label'] for y in x) for x,r in zip(top,b)),'majority':sum(r['label']==min(m['classes']) for r in b)}
 f={'vector':b[0]['vector']};out.mkdir()
 for k,v in [('weights',m),('evaluation',e),('fixture',f),('fixture-result',predict(m,f['vector']))]:(out/(k+'.json')).write_bytes(enc(v))
 (out/'shard-a.json').write_bytes(enc(a[:2]));(out/'shard-b.json').write_bytes(enc(a[2:4]))
 return e
def cli():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 for mode in ('train','summarize','merge','predict'):
  a=s.add_parser(mode)
  if mode=='merge':a.add_argument('inputs',type=Path,nargs='+')
  else:a.add_argument('input',type=Path)
  if mode=='train':a.add_argument('out',type=Path)
  if mode=='predict':a.add_argument('fixture',type=Path)
 q=p.parse_args()
 try:
  r=train(q.input,q.out) if q.cmd=='train' else summarize(get(q.input)) if q.cmd=='summarize' else merge([get(p) for p in q.inputs]) if q.cmd=='merge' else predict(get(q.input),get(q.fixture)['vector'])
  sys.stdout.buffer.write(enc(r));return 0
 except (ValueError,TypeError,KeyError,OSError,OverflowError,zipfile.BadZipFile) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(cli())
