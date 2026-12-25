"""ContextParcel: budget-bounded, citation-preserving assembly over SSA counts."""
import argparse, collections, hashlib, json, re, statistics, sys, zipfile
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
PAGE='https://www.ssa.gov/oact/babynames/limits.html'
def enc(x):return json.dumps(x,sort_keys=True,indent=2,ensure_ascii=False,allow_nan=False)+'\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
 if p.stat().st_size>5_000_000:raise ValueError('input too large')
 return json.loads(p.read_bytes())
def source(path):
 if path.stat().st_size>60_000_000:raise ValueError('input archive too large')
 out={}
 with zipfile.ZipFile(path) as z:
  for y in range(2000,2020):
   match=[i for i in z.infolist() if i.filename==f'yob{y}.txt']
   if len(match)!=1 or match[0].file_size>2_000_000:raise ValueError('missing or ambiguous SSA file')
   for l in z.read(match[0]).decode('ascii').splitlines():
    n,s,c=l.split(',');c=int(c)
    if not re.fullmatch('[A-Za-z]+',n) or s not in ('M','F') or c<5:raise ValueError('bad public aggregate row')
    by=out.setdefault(n.casefold(),{})
    by[y]=by.get(y,0)+c
 return sha(path.read_bytes()),out
def cases(d,a,b):
 return [(n,y,q[y-2],q[y-1],q[y]) for n,q in sorted(d.items()) for y in range(a,b+1) if all(k in q for k in (y-2,y-1,y)) and q[y-1]>=200]
def bucket(n):return str(len(str(n)))
def fit(r):
 g=collections.defaultdict(list)
 for _,_,a,b,c in r:g[bucket(b)].append((c-b)/b)
 return {k:round(statistics.median(v),10) for k,v in g.items() if len(v)>=10}
def estimate(a,b,k,w):
 if k=='last':v=b
 elif k=='trend':v=b+b-a
 else:v=b*(1+w.get(bucket(b),0))
 return round(max(0,v),6)
def score(r,w):
 return {k:round(statistics.mean(abs(estimate(a,b,k,w)-c) for _,_,a,b,c in r),7) for k in ('last','trend','binned')}
def context(x,names,limit,w,expected=None):
 if x['schema']!='contextparcel.source.v1' or w['attribution']!=AUTHOR or x['source_sha256']!=w['source_sha256'] or w['selected'] not in ('last','trend','binned') or not 200<=limit<=100000:raise ValueError('source, model or budget mismatch')
 if expected and sha(enc(x).encode())!=expected:raise ValueError('source artifact digest differs')
 if not names or len(names)>100 or any(not re.fullmatch('[A-Za-z]{1,80}',n) for n in names):raise ValueError('invalid query name')
 chosen=[];omitted=[]
 for n in dict.fromkeys(s.casefold() for s in names):
  data=x['names'].get(n)
  if not data:omitted.append({'key':n,'reason':'not_present'});continue
  ys=sorted(data)
  if len(ys)<2 or any(type(data[y]) is not int or data[y]<5 or not re.fullmatch(r'20[01][0-9]',y) for y in ys):raise ValueError('invalid source data')
  item={'key':n,'public_aggregate_counts':data,'citation':{'publisher':'US Social Security Administration','url':PAGE,'archive_sha256':x['source_sha256'],'row_sha256':sha(enc(data).encode())}}
  if int(ys[-1])-int(ys[-2])==1:item['archival_reference_next_year_count']=estimate(data[ys[-2]],data[ys[-1]],w['selected'],w['growth'])
  if len(enc(chosen+[item]).encode())>limit:omitted.append({'key':n,'reason':'byte_budget'})
  else:chosen.append(item)
 return {'evidence_byte_budget':limit,'evidence_bytes':len(enc(chosen).encode()),'evidence':chosen,'omitted':omitted}
def train(p,o):
 pin,rows=source(p);a=cases(rows,2002,2011);b=cases(rows,2012,2014);c=cases(rows,2015,2019)
 dev=score(b,fit(a));k=min(dev,key=lambda k:(dev[k],k));growth=fit(a+b)
 w={'attribution':AUTHOR,'source_sha256':pin,'selected':k,'growth':growth}
 e={'source_sha256':pin,'selected':k,'fit_rows':len(a),'development_rows':len(b),'heldout_rows':len(c),'heldout_sha256':sha(enc(c).encode()),'development':dev,'holdout':score(c,growth)}
 names=['emma','liam','olivia','noah','ava','james','mia','benjamin','sophia','lucas']
 x={'schema':'contextparcel.source.v1','source_sha256':pin,'names':{n:{str(y):v for y,v in rows[n].items() if 2015<=y<=2019} for n in names}}
 o.mkdir()
 for name,data in [('weights',w),('evaluation',e),('fixture',x),('fixture-result',context(x,names,1700,w))]:
  (o/(name+'.json')).write_text(enc(data),encoding='utf8')
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='cmd',required=True)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('assemble');a.add_argument('source',type=Path);a.add_argument('weights',type=Path);a.add_argument('names',nargs='+');a.add_argument('--bytes',type=int,default=1700);a.add_argument('--pin');a.add_argument('--trained',action='store_true')
 z=p.parse_args()
 try:
  r=train(z.source,z.out) if z.cmd=='train' else context(read(z.source),z.names,z.bytes,({**read(z.weights),'selected':'binned'} if z.trained else read(z.weights)),z.pin)
  print(enc(r),end='');return 0
 except (ValueError,TypeError,KeyError,ArithmeticError,OSError,zipfile.BadZipFile) as e:print(f'ContextParcel: {e}',file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

