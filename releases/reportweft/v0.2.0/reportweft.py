"""ReportWeft: exact citation-bearing Markdown for country indicator snapshots."""
import argparse, collections, hashlib, json, math, re, statistics as st, sys
from pathlib import Path
AUTHOR='Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC'
IND='EG.ELC.ACCS.ZS'
PAGE='https://data.worldbank.org/indicator/'+IND
def enc(v):return json.dumps(v,indent=2,sort_keys=True,allow_nan=False,ensure_ascii=False)+'\n'
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p,limit=8_000_000):
 if p.stat().st_size>limit:raise ValueError('input too large')
 b=p.read_bytes();return sha(b),json.loads(b)
def unpack(v):
 if not isinstance(v,list) or len(v)!=2 or v[0]['pages']!=1 or len(v[1])!=v[0]['total']:raise ValueError('expected complete World Bank response')
 return v[1]
def data(series,countries):
 hd,a=read(series);hc,b=read(countries)
 labels={r['id']:r['name'] for r in unpack(b) if r['region']['id']!='NA'}
 d=collections.defaultdict(dict)
 for r in unpack(a):
  if r['indicator']['id']!=IND:raise ValueError('unexpected series')
  code=r['countryiso3code']; y=int(r['date']); x=r['value']
  if code not in labels or x is None:continue
  if y in d[code] or not 0<=x<=100:raise ValueError('invalid or duplicate indicator value')
  d[code][y]=x
 return {'indicator':hd,'countries':hc},d,labels
def pairs(d,lo,hi):
 return [(c,y,ys[y],ys[y-1],ys[y-2],ys[y-3]) for c,ys in sorted(d.items()) for y in range(lo,hi+1) if all(z in ys for z in range(y-3,y+1))]
def learn(rows):
 group=collections.defaultdict(list)
 for c,y,a,p,q,r in rows:
  group['pooled'].append(a-p);group[str(min(9,int(p//10)))].append(a-p)
 return {k:round(st.median(v),9) for k,v in group.items() if len(v)>=10}
def pred(row,k,coef):
 c,y,a,p,q,r=row
 if k=='persistence':b=p
 elif k=='trend':b=p+(p-r)/2
 elif k=='annual_trend':b=p+p-q
 else:b=p+coef.get(str(min(9,int(p//10))),coef['pooled'])
 return round(min(100,max(0,b)),9)
def metrics(rows,coef):
 return {m:round(st.mean(abs(r[2]-pred(r,m,coef)) for r in rows),8) for m in ('persistence','trend','annual_trend','binned')}
def clean(t):
 return re.sub(r'([\\|*_\[\]<>!#\x00-\x1f])',r'\\\1',t)
def report(d,labels,c,start,end,w=None):
 if c not in d or not 2005<=start<=end<=2023:raise ValueError('unknown country or year range')
 x=d[c]; title=clean(labels[c]); a=[f'# Electricity access: {title} ({c})','',f'Source: [World Bank indicator {IND}]({PAGE}). Unit: percent of population.','',f'Observation snapshot SHA-256: {w["source"]["indicator"]}. Country metadata SHA-256: {w["source"]["countries"]}.','',
 '| Year | Published observation | Prior-data historical reference |','| --- | ---: | ---: |']
 for y in range(start,end+1):
  actual=f'{x[y]:.2f}%' if y in x else 'Missing'
  ref='Not computed'
  if y>=2022 and all(q in x for q in (y-1,y-2,y-3)):
   r=(c,y,x.get(y),x[y-1],x[y-2],x[y-3]);ref=f'{pred(r,w["selected"],w["coefficients"]):.2f}%'
  a.append(f'| {y} | {actual} | {ref} |')
 a.extend(['','Historical reference is not a published statistic, and never replaces missing source values.','',AUTHOR])
 return '\n'.join(a)+'\n'
def train(src,meta,out):
 pin,d,labels=data(src,meta)
 tr=pairs(d,2008,2018);v=pairs(d,2019,2021);test=pairs(d,2022,2023)
 if min(map(len,(tr,v,test)))<100:raise ValueError('insufficient chronological data')
 co=learn(tr);dev=metrics(v,co);best=min(dev,key=lambda k:(dev[k],k));co=learn(tr+v)
 w={'schema':'reportweft.weights.v1','attribution':AUTHOR,'source':pin,'selected':best,'coefficients':co}
 e={'source':pin,'fit_rows':len(tr),'development_rows':len(v),'test_rows':len(test),'test_sha256':sha(enc(test).encode()),'development':dev,'heldout':metrics(test,co),'selected':best,'countries':len(d)}
 out.mkdir()
 for name,obj in [('weights',w),('evaluation',e)]: (out/(name+'.json')).write_text(enc(obj),encoding='utf-8')
 c='KEN';fixture={'labels':{c:labels[c]},'data':{c:{str(y):d[c][y] for y in range(2019,2024) if y in d[c]}},'country':c,'start':2021,'end':2023}
 (out/'example.json').write_text(enc(fixture),encoding='utf-8')
 (out/'example-report.md').write_text(report(d,labels,c,2021,2023,w),encoding='utf-8')
 return e
def main():
 p=argparse.ArgumentParser(description=__doc__);s=p.add_subparsers(dest='mode',required=True)
 a=s.add_parser('train');a.add_argument('source',type=Path);a.add_argument('countries',type=Path);a.add_argument('out',type=Path)
 a=s.add_parser('report');a.add_argument('source',type=Path);a.add_argument('countries',type=Path);a.add_argument('weights',type=Path);a.add_argument('country');a.add_argument('start',type=int);a.add_argument('end',type=int)
 a=s.add_parser('example');a.add_argument('fixture',type=Path);a.add_argument('weights',type=Path)
 z=p.parse_args()
 try:
  if z.mode=='train':r=enc(train(z.source,z.countries,z.out))
  else:
   _,w=read(z.weights)
   if w['schema']!='reportweft.weights.v1' or w['attribution']!=AUTHOR:raise ValueError('invalid weights')
   if z.mode=='report':
    pin,d,l=data(z.source,z.countries)
    if pin!=w['source']:raise ValueError('source digest differs from matched model')
    r=report(d,l,z.country,z.start,z.end,w)
   else:
    _,f=read(z.fixture)
    d={k:{int(y):v for y,v in a.items()} for k,a in f['data'].items()}
    r=report(d,f['labels'],f['country'],f['start'],f['end'],w)
  print(r,end='');return 0
 except (ValueError,TypeError,KeyError,OSError,ArithmeticError) as e:print(e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())

