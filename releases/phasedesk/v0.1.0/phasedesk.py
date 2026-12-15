"""Prepare blind double review and close motion labels only on consensus or adjudication."""
import argparse,json,re,sys
from pathlib import Path
from phase_model import enc,sha,features,score
def read(p):
 b=p.read_bytes()
 if len(b)>6_000_000:raise ValueError('input too large')
 def unique(pairs):
  d={}
  for k,v in pairs:
   if k in d:raise ValueError('duplicate JSON field')
   d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique)
def key(x):
 if type(x) is not str or not re.fullmatch('[a-zA-Z0-9_.-]{1,70}',x):raise ValueError('invalid case or reviewer ID')
 return x
def rows(q):
 if type(q) is not list or not 1<=len(q)<=5000:raise ValueError('invalid case list size')
 d={}
 for a in q:
  if type(a) is not dict or set(a)!={'id','features'} or key(a['id']) in d:raise ValueError('invalid or duplicate case')
  d[a['id']]=features(a['features'])
 return d
def plan(q,a,b,chair):
 d=rows(q)
 slots=list(map(key,(a,b,chair)))
 if len(set(slots))!=3:raise ValueError('reviewers and adjudicator must be distinct')
 return {'batch':sha(enc(q)),'panel':slots,'ids':sorted(d)}
def binding(p):return sha(enc(p))
def packet(q,p,who):
 if p!=plan(q,*p['panel']) or who not in p['panel'][:2]:raise ValueError('plan or reviewer mismatch')
 return {'plan':binding(p),'reviewer':who,'cases':q}
def votes(p,q,who,allowed,subset=None):
 if type(q) is not dict or set(q)!={'plan','reviewer','labels'} or q['plan']!=binding(p) or q['reviewer']!=who or type(q['labels']) is not dict:
  raise ValueError('decision identity or plan mismatch')
 d=q['labels']
 if any(k not in (p['ids'] if subset is None else subset) or v not in allowed for k,v in d.items()):
  raise ValueError('unknown case or invalid phase')
 return d
def finalize(q,p,x,y,c=None):
 if p!=plan(q,*p['panel']):raise ValueError('plan changed')
 allowed=['D','H','P','R','S'];a,b,n=p['panel']
 x=votes(p,x,a,allowed);y=votes(p,y,b,allowed)
 final={};conflicts={};missing=[]
 for i in p['ids']:
  if i not in x or i not in y:missing.append(i)
  elif x[i]==y[i]:final[i]={'phase':x[i],'source':'agreement'}
  else:conflicts[i]=[x[i],y[i]]
 if c is not None:
  for i,v in votes(p,c,n,allowed,conflicts).items():
   final[i]={'phase':v,'source':'adjudicated'};del conflicts[i]
 return {'plan':binding(p),'final':final,'missing_second_vote':missing,'unresolved_conflicts':conflicts,'complete':not (missing or conflicts)}
def valid_model(m):
 if set(m)!={'schema','attribution','labels','trees'} or m['schema']!='stackweft.phasedesk.forest.v1' or m['labels']!=['D','H','P','R','S'] or not 1<=len(m['trees'])<=64:raise ValueError('invalid model identity')
 for t in m['trees']:
  if not 1<=len(t)<=4096:raise ValueError('tree size')
  for i,r in enumerate(t):
   if len(r)==2 and r[0]==-1:
    if len(r[1])!=5 or any(type(x) not in (int,float) or not 0<=x<=1 for x in r[1]) or abs(sum(r[1])-1)>1e-8:raise ValueError('invalid leaf')
   elif len(r)==4 and type(r[0]) is int and 0<=r[0]<32 and type(r[1]) in (int,float) and abs(r[1])<=100 and all(type(x) is int and i<x<len(t) for x in r[2:]):
    pass
   else:raise ValueError('invalid or cyclic split')
 return m
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 for command,names in [('plan',('cases','a','b','chair')),('packet',('cases','plan','reviewer')),('suggest',('cases','weights')),('finalize',('cases','plan','first','second'))]:
  q=s.add_parser(command)
  for n in names:q.add_argument(n,type=str)
  if command=='finalize':q.add_argument('--adjudication',type=Path)
 z=p.parse_args()
 try:
  q=read(Path(z.cases))
  if z.cmd=='plan':r=plan(q,z.a,z.b,z.chair)
  elif z.cmd=='packet':r=packet(q,read(Path(z.plan)),z.reviewer)
  elif z.cmd=='suggest':
   m=valid_model(read(Path(z.weights)));r={'batch':sha(enc(q)),'review_only':True,'suggestions':{k:score(m,v) for k,v in rows(q).items()}}
  else:r=finalize(q,read(Path(z.plan)),read(Path(z.first)),read(Path(z.second)),read(z.adjudication) if z.adjudication else None)
  sys.stdout.buffer.write(enc(r));return 3 if r.get('complete') is False else 0
 except (ValueError,OSError,TypeError,KeyError,RecursionError) as e:
  print(f'phasedesk: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
