"""Suggest historical chord changes and audition a user-specified chord locally."""
import argparse,collections,csv,hashlib,json,math,re,struct,sys,wave,zipfile
from pathlib import Path
ATTR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PIN='6b5a0d52262839ead7605b8b95f455d464299a245638f44990fcb443bd0f4aaf'
NOTES={'C':0,'D':2,'E':4,'F':5,'G':7,'A':9,'B':11}
def enc(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+'\n').encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def read(p):
 if p.stat().st_size>4_000_000:raise ValueError('input too large')
 return p.read_bytes()
def changes(p):
 if sha(read(p))!=PIN:raise ValueError('source digest differs')
 y=collections.defaultdict(list)
 with zipfile.ZipFile(p) as z:
  data=z.read('jsbach_chorals_harmony.data').decode('ascii')
 for r in csv.reader(data.splitlines()):
  if len(r)!=17:raise ValueError('invalid published row')
  a,k=r[0].strip(),int(r[1]); label=r[-1].strip()
  if not label or len(label)>30:raise ValueError('invalid harmony label')
  y[a].append((k,label))
 out={}
 for a,rows in y.items():
  s=[]
  for k,c in sorted(rows):
   if not s or s[-1]!=c:s.append(c)
  out[a]=list(zip(s,s[1:]))
 return out
def suggest(w,c):
 if w.get('source_sha256')!=PIN or w.get('attribution')!=ATTR:raise ValueError('invalid model')
 d=w['transitions'].get(c)
 if not d:return {'previous':c,'suggestions':[]}
 t=sum(d.values())
 return {'previous':c,'suggestions':[{'chord':k,'training_count':v,'share':round(v/t,8)} for k,v in sorted(d.items(),key=lambda r:(-r[1],r[0]))[:5]]}
def train(p,o):
 data=changes(p)
 # Keep variants of the same chorale (same numeric root ID) in one partition.
 group=lambda k:re.match(r'\d+',k).group() if re.match(r'\d+',k) else k
 test=lambda k:int(sha(group(k).encode())[:8],16)%5==0
 a=[v for k,rows in sorted(data.items()) if not test(k) for v in rows]
 b=[v for k,rows in sorted(data.items()) if test(k) for v in rows]
 d=collections.defaultdict(collections.Counter)
 for x,y in a:d[x][y]+=1
 w={'source_sha256':PIN,'attribution':ATTR,'transitions':{k:dict(v) for k,v in d.items()}}
 majority=sorted(collections.Counter(y for x,y in a).items(),key=lambda r:(-r[1],r[0]))[0][0]
 picks=[suggest(w,x)['suggestions'] for x,y in b]
 e={'train_changes':len(a),'heldout_changes':len(b),'heldout_chorales':sum(test(k) for k in data),'heldout_sha256':sha(enc(b)),
    'top1':sum(bool(p) and p[0]['chord']==y for p,(x,y) in zip(picks,b)),'top5':sum(any(r['chord']==y for r in p) for p,(x,y) in zip(picks,b)),
    'majority':sum(y==majority for x,y in b),'unseen_predecessors':sum(not p for p in picks)}
 f={'previous':b[0][0]};o.mkdir()
 for k,v in [('weights',w),('evaluation',e),('fixture',f),('fixture-result',suggest(w,f['previous']))]:(o/(k+'.json')).write_bytes(enc(v))
 return e
def audition(symbol,path):
 m=re.fullmatch(r'([A-G])([b#]?)(m?)',symbol)
 if not m:raise ValueError('use a major or minor triad, e.g. C or F#m')
 n=NOTES[m[1]]+{'':0,'#':1,'b':-1}[m[2]]
 freq=[440*2**((60+n+k-69)/12) for k in (0,3 if m[3] else 4,7)]
 # One second at 16 kHz. Bounded product-supplied audio only; no recorder/playback.
 buf=b''.join(struct.pack('<h',round(5000*min(i/300,(15999-i)/1000,1)*sum(math.sin(math.tau*f*i/16000) for f in freq))) for i in range(16000))
 with path.open('xb') as f:
  with wave.open(f,'wb') as w:w.setparams((1,2,16000,16000,'NONE','not compressed'));w.writeframes(buf)
 return {'chord':symbol,'seconds':1}
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('predict');a.add_argument('weights',type=Path);a.add_argument('fixture',type=Path)
 a=s.add_parser('audition');a.add_argument('chord');a.add_argument('out',type=Path)
 r=p.parse_args()
 try:
  q=train(r.source,r.out) if r.cmd=='train' else suggest(json.loads(read(r.weights)),json.loads(read(r.fixture))['previous']) if r.cmd=='predict' else audition(r.chord,r.out)
  sys.stdout.buffer.write(enc(q));return 0
 except (OSError,ValueError,KeyError,TypeError,zipfile.BadZipFile) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
