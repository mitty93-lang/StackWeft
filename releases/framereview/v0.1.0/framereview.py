"""Review numerical utterance frames with explicit human dispositions."""
import argparse,hashlib,json,math,statistics,sys,zipfile
from pathlib import Path
PIN='e5e4490ac4f18f12bff838ac9272367d192744c549dc0b69a55b6d5c640ab25f'
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 if p.stat().st_size>2_000_000:raise ValueError('input exceeds 2 MB')
 return p.read_bytes()
def checked(frames):
 if type(frames) is not list or not 3<=len(frames)<=100:raise ValueError('expected 3–100 frames')
 if any(type(r) is not list or len(r)!=12 or any(type(x) not in (int,float) or not -1000<=x<=1000 for x in r) for r in frames):raise ValueError('invalid 12-component acoustic frame')
 return frames
def feat(x):
 return sum(abs(a-b) for a,b in zip(x[0],x[2]))
def load_source(p):
 if sha(read(p))!=PIN:raise ValueError('wrong original source digest')
 out=[]
 with zipfile.ZipFile(p) as z:
  for part in ('train','test'):
   sizes=list(map(int,z.read('size_ae.'+part).split()))
   rows=[[list(map(float,l.split())) for l in r.splitlines()] for r in z.read('ae.'+part).decode('ascii').strip().split('\n\n') if r.strip()]
   if len(sizes)!=9 or sum(sizes)!=len(rows):raise ValueError('speaker partition mismatch')
   i=0
   for g,n in enumerate(sizes):
    for r in rows[i:i+n]:out.append((g,checked(r)))
    i+=n
 return out
def forecast(w,f):
 if w.get('attribution')!=ATTR or w.get('source_sha256')!=PIN:raise ValueError('invalid model envelope')
 return round(max(3,min(100,w['mean']+w['slope']*(feat(checked(f))-w['center']))),5)
def audit(w,doc):
 if set(doc)!={'frames'}:raise ValueError('invalid audit payload')
 f=checked(doc['frames']);n=forecast(w,f)
 return {'source_sha256':sha(enc(doc)),'observed':len(f),'forecast':n,'absolute_error':round(abs(n-len(f)),5),'review':'requested' if abs(n-len(f))>w['review_threshold'] else 'optional','approved':False}
def train(p,out):
 data=load_source(p);a=[x for g,x in data if g not in (0,3,6)];b=[x for g,x in data if g in (0,3,6)]
 x=[feat(q) for q in a];y=list(map(len,a));cx=statistics.mean(x);cy=statistics.mean(y)
 c=sum((v-cx)*(n-cy) for v,n in zip(x,y))/(sum((v-cx)**2 for v in x)+10)
 w={'attribution':ATTR,'source_sha256':PIN,'center':round(cx,10),'mean':round(cy,10),'slope':round(c,10)}
 err=sorted(abs(len(q)-forecast(w,q)) for q in a);w['review_threshold']=err[math.ceil(len(err)*.9)-1]
 e={'train_framesets':len(a),'heldout_framesets':len(b),'heldout_speakers':3,'heldout_sha256':sha(enc(b)),
    'mae_frames':round(statistics.mean(abs(len(q)-forecast(w,q)) for q in b),7),
    'median_baseline_mae':round(statistics.mean(abs(len(q)-statistics.median(y)) for q in b),7)}
 f={'frames':b[0]};out.mkdir()
 for n,v in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',audit(w,f))]:(out/(n+'.json')).write_bytes(enc(v))
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('audit');a.add_argument('weights',type=Path);a.add_argument('fixture',type=Path)
 a=s.add_parser('decide');a.add_argument('audit',type=Path);a.add_argument('decision',choices=('accept','return','escalate'));a.add_argument('out',type=Path)
 q=p.parse_args()
 try:
  if q.cmd=='train':v=train(q.source,q.out)
  elif q.cmd=='audit':v=audit(json.loads(read(q.weights)),json.loads(read(q.fixture)))
  else:
   b=read(q.audit);x=json.loads(b)
   if set(x)!={'source_sha256','observed','forecast','absolute_error','review','approved'} or x['approved'] is not False:raise ValueError('expected undecided audit')
   v={'audit_sha256':sha(b),'input_sha256':x['source_sha256'],'human_disposition':q.decision}
   with q.out.open('xb') as f:f.write(enc(v))
  sys.stdout.buffer.write(enc(v));return 0
 except (ValueError,TypeError,OSError,KeyError,zipfile.BadZipFile) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
